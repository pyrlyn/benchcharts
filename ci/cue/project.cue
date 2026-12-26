package ci

import "github.com/pyrlyn/ci/pipeline"

pipeline.#Project

// Actions that only this repository uses; the common ones are in github.com/pyrlyn/ci/steps.
pins: {
	configurePages:      {repo: "actions/configure-pages", sha: "45bfe0192ca1faeb007ade9deae92b16b8254a0d", tag: "v6.0.0"}
	deployPages:         {repo: "actions/deploy-pages", sha: "368f82528645a54fb793d4d04e342629a3f51346", tag: "v5.0.1"}
	uploadPagesArtifact: {repo: "actions/upload-pages-artifact", sha: "fc324d3547104276b827a68afc52ff2a11cc49c9", tag: "v5.0.0"}
}
