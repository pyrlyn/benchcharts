package ci

import (
	shared "github.com/pyrlyn/ci/steps"
)

workflows: release: {
	name: "Release"

	// Push a tag vX.Y.Z on main (matching __version__ in src/pyrlyn_charts/__init__.py) to publish:
	//   1. sdist + wheel attached to a GitHub Release (GITHUB_TOKEN only, no PyPI account), and
	//   2. optionally a PEP 503 "simple" index on GitHub Pages linking to those release files, when the
	//      repository variable PUBLISH_PAGES_INDEX is "true" and Pages is set to "GitHub Actions".
	// GitHub Packages has no Python (PyPI) registry, so Releases (+ Pages) are the GitHub-hosted option.
	on: {
		push: tags: ["v*"]
		workflow_dispatch: inputs: tag: {
			description: "Existing tag to (re)publish the Pages index for"
			required:    true
		}
	}
	permissions: contents: "read"
	concurrency: {
		group:                "release-${{ github.ref }}"
		"cancel-in-progress": false
	}
	jobs: {
		release: {
			name:              "build and release"
			if:                "github.event_name == 'push'"
			"runs-on":         "ubuntu-26.04"
			"timeout-minutes": 10
			permissions: contents: "write"
			steps: [{
				uses: shared.#Actions.checkout.ref
				with: "persist-credentials": false
			}, {
				uses: shared.#Actions.setupPython.ref
				with: "python-version": "3.15"
			}, {
				name: "Check that the tag matches the package version"
				run: """
					version=$(python -c "import re; print(re.search(r'__version__ = \\"(.+?)\\"', open('src/pyrlyn_charts/__init__.py').read()).group(1))")
					test "v${version}" = "${GITHUB_REF_NAME}" || { echo "tag ${GITHUB_REF_NAME} != v${version}"; exit 1; }

					"""
			}, {
				name: "Unit tests"
				run:  "PYTHONPATH=src python -m unittest discover -s tests"
			}, {
				name: "Build sdist and wheel"
				run: """
					python -m pip install --upgrade build
					python -m build
					(cd dist && sha256sum -- * > SHA256SUMS)

					"""
			}, {
				name: "Create the GitHub Release"
				env: GH_TOKEN: "${{ github.token }}"
				run: """
					gh release create "${GITHUB_REF_NAME}" dist/* --repo "${GITHUB_REPOSITORY}" \\
					  --title "pyrlyn-charts ${GITHUB_REF_NAME#v}" --generate-notes --verify-tag

					"""
			}]
		}
		index: {
			name:              "pages index"
			needs:             "release"
			if:                "always() && (needs.release.result == 'success' || github.event_name == 'workflow_dispatch') && vars.PUBLISH_PAGES_INDEX == 'true'"
			"runs-on":         "ubuntu-26.04"
			"timeout-minutes": 10
			permissions: {
				contents:   "read"
				pages:      "write"
				"id-token": "write"
			}
			environment: {
				name: "github-pages"
				url:  "${{ steps.deploy.outputs.page_url }}"
			}
			steps: [{
				uses: shared.#Actions.checkout.ref
				with: "persist-credentials": false
			}, {
				name: "Build the PEP 503 simple index from all releases"
				env: GITHUB_TOKEN: "${{ github.token }}"
				run: #"python3 scripts/build_index.py --repo "${GITHUB_REPOSITORY}" --out site"#
			}, {
				uses: pins.configurePages.ref
			}, {
				uses: pins.uploadPagesArtifact.ref
				with: path: "site"
			}, {
				id:   "deploy"
				uses: pins.deployPages.ref
			}]
		}
	}
}
