package ci

import (
	"github.com/pyrlyn/ci/pipeline"
	shared "github.com/pyrlyn/ci/steps"
)

// Order: the Linux tests, then macOS, the package and SonarCloud; a failed job stops the rest. The
// repository has no linter.
// A pull request starts CI once, when it is opened or marked ready for review; drafts and later
// pushes start nothing. Comment `/ci` or `run ci` on the pull request to run it for the last commit
// (ci-command.yml). `manual-result` copies the result of such a run to the commit.
workflows: ci: {
	name: "CI"
	on: {
		push: branches:      ["main"]
		pull_request: types: pipeline.#PullRequestTypes
		workflow_dispatch: null
	}
	permissions: contents: "read"

	// A pull request and the manual runs on its branch share a group, so a new run replaces the old one.
	concurrency: pipeline.#Concurrency & {#push: "ref"}
	jobs: {
		workflows: pipeline.#Generated & {#stopRun: true}
		"test-linux": {
			name:              "test (py${{ matrix.python }}, ubuntu-24.04)"
			if:                pipeline.#NotDraft
			"runs-on":         "ubuntu-24.04"
			"timeout-minutes": 10
			strategy: {
				"fail-fast": true
				matrix: python: ["3.9", "3.11", "3.13"]
			}
			steps: [{
				uses: shared.#Actions.checkout.ref
				with: "persist-credentials": false
			}, {
				uses: shared.#Actions.setupPython.ref
				with: "python-version": "${{ matrix.python }}"
			}, {
				name: "Unit tests (standard library only)"
				run: """
					python3 --version
					PYTHONPATH=src python3 -m unittest discover -s tests -v

					"""
			}]
		}
		"test-macos": {
			name:              "test (pysystem, macos-15)" // the runner's own python3
			needs:             ["workflows", "test-linux"]
			"runs-on":         "macos-15"
			"timeout-minutes": 10
			permissions: {
				contents: "read"
				actions:  "write" // stop the run when this job fails
			}
			steps: [{
				uses: shared.#Actions.checkout.ref
				with: "persist-credentials": false
			}, {
				name: "Unit tests (standard library only)"
				run: """
					python3 --version
					PYTHONPATH=src python3 -m unittest discover -s tests -v

					"""
			}, {
				if:   "failure()"
				uses: pipeline.#Uses.stopRun
			}]
		}
		package: {
			name:              "package"
			needs:             ["workflows", "test-linux"]
			"runs-on":         "ubuntu-26.04"
			"timeout-minutes": 10
			permissions: {
				contents: "read"
				actions:  "write" // stop the run when this job fails
			}
			steps: [{
				uses: shared.#Actions.checkout.ref
				with: "persist-credentials": false
			}, {
				uses: shared.#Actions.setupPython.ref
				with: "python-version": "3.15"
			}, {
				name: "Build sdist and wheel"
				run: """
					python -m pip install --upgrade build
					python -m build
					ls -l dist

					"""
			}, {
				name: "Install the wheel in a clean venv and smoke-test it"
				run: """
					python -m venv /tmp/venv
					/tmp/venv/bin/pip install dist/*.whl
					cd /tmp
					/tmp/venv/bin/pyrlyn-charts --version
					/tmp/venv/bin/pyrlyn-charts demo /tmp/demo --no-png
					/tmp/venv/bin/python -c "import pyrlyn_charts, sys; print(pyrlyn_charts.__version__)"

					"""
			}, {
				if:   "failure()"
				uses: pipeline.#Uses.stopRun
			}]
		}
		sonar: {
			needs: ["workflows", "test-linux"]
			if:    "github.event_name != 'pull_request' || github.base_ref == 'main'"
			permissions: {
				contents:        "read"
				actions:         "write"
				"pull-requests": "read"
			}
			uses: "./.github/workflows/sonarcloud.yml"
			secrets: SONAR_TOKEN: "${{ secrets.SONAR_TOKEN }}"
		}
		"manual-result": pipeline.#ManualResult & {needs: ["workflows", "test-linux", "test-macos", "package", "sonar"]}
	}
}
