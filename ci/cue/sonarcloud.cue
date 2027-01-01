package ci

import (
	"github.com/pyrlyn/ci/pipeline"
	shared "github.com/pyrlyn/ci/steps"
)

// Called by ci.yml after the Linux tests, on pull requests and pushes to main.
workflows: sonarcloud: {
	name: "SonarCloud"
	on: {
		workflow_call: secrets: SONAR_TOKEN: required: false // empty for forks, where the analysis is skipped
		workflow_dispatch: null
	}
	permissions: contents: "read"
	concurrency: {
		group:                "sonar-${{ github.event.pull_request.number || github.ref }}"
		"cancel-in-progress": "${{ github.event_name == 'pull_request' }}"
	}
	jobs: analysis: {
		// Fork and Dependabot PRs do not receive the organization token. Never use pull_request_target.
		if:                "github.actor != 'dependabot[bot]' && (github.event_name != 'pull_request' || (github.event.pull_request.head.repo.full_name == github.repository && github.event.pull_request.user.login != 'dependabot[bot]' && !github.event.pull_request.draft))"
		"runs-on":         "ubuntu-latest"
		"timeout-minutes": 20
		permissions: {
			contents:        "read"
			actions:         "write" // stop the run when this job fails
			"pull-requests": "read"  // find the pull request of a manual run
		}
		steps: [{
			uses: shared.#Actions.checkout.ref
			with: {
				"fetch-depth":         0
				"persist-credentials": false
			}
		}, {
			// A manual run has no pull request event, so the scanner is told which one it analyses.
			name: "Find the pull request of a manual run"
			id:   "pull"
			if:   "github.event_name == 'workflow_dispatch'"
			env: GH_TOKEN: "${{ github.token }}"
			run: """
				args=$(gh api -X GET "repos/$GITHUB_REPOSITORY/pulls" -f state=open \\
				  -f head="$GITHUB_REPOSITORY_OWNER:$GITHUB_REF_NAME" \\
				  --jq '.[0] // empty | "-Dsonar.pullrequest.key=\\(.number) -Dsonar.pullrequest.branch=\\(.head.ref) -Dsonar.pullrequest.base=\\(.base.ref)"')
				echo "args=$args" >> "$GITHUB_OUTPUT"

				"""
		}, {
			name: "Run the tests and collect coverage"
			run: """
				python3 -m venv "$RUNNER_TEMP/coverage-venv"
				python="$RUNNER_TEMP/coverage-venv/bin/python"
				"$python" -m pip install --quiet --disable-pip-version-check coverage==7.10.6
				PYTHONPATH=src "$python" -m coverage run -m unittest discover -s tests
				"$python" -m coverage report --show-missing
				"$python" -m coverage xml
				"""
		}, {
			name: "SonarCloud scan"
			uses: shared.#Actions.sonar.ref
			with: args:       "${{ steps.pull.outputs.args }}"
			env: SONAR_TOKEN: "${{ secrets.SONAR_TOKEN }}"
		}, {
			if:   "failure()"
			uses: pipeline.#Uses.stopRun
		}]
	}
}
