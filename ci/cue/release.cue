package ci

import (
	shared "github.com/pyrlyn/ci/steps"
)

workflows: release: {
	name: "Release"

	// Push a tag vX.Y.Z on main (matching __version__ in src/pyrlyn_charts/__init__.py) to publish the
	// sdist and the wheel on a GitHub Release (GITHUB_TOKEN only, no PyPI account).
	// GitHub Packages has no Python (PyPI) registry, so Releases are the GitHub-hosted option. GitHub Pages
	// belongs to the website (website.yml): a deployment from here would replace it.
	on: push: tags: ["v*"]
	permissions: contents: "read"
	concurrency: {
		group:                "release-${{ github.ref }}"
		"cancel-in-progress": false
	}
	jobs: {
		release: {
			name:              "build and release"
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
	}
}
