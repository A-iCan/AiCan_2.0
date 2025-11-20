## Phase 4: Full Automation (The New CI/CD)

GitHub Actions are disabled. The following steps replace our CI/CD pipeline. This is the **only** approved path to "full automation."

### 1. Connect Repository

1.  In the Google Cloud Console, navigate to **Cloud Build** > **Triggers**.

2.  Click **Connect repository**.

3.  Select **GitHub** (Cloud Build GitHub App).

4.  Authenticate and select the `A-iCan/AiCan_2.0` repository.

### 2. Create the Deploy Trigger

1.  Click **Create trigger**.

2.  **Name:** `deploy-main-to-cloud-run`

3.  **Event:** Push to a branch

4.  **Source:** `^main$` (This regex targets the `main` branch)

5.  **Configuration:**

    * **Type:** Cloud Build configuration file (yaml or json)

    * **Location:** `/cloudbuild.yaml` (This points to the file in our repo)

6.  Click **Create**.

### 3. (Optional) Create PR Trigger

Create a second trigger named `pr-build-only` that points to the same `cloudbuild.yaml` but overrides the entrypoint to *only* run the `build-image` step and *not* the `deploy-service` step.

* **Event:** Pull request

* **Source:** `.*` (All branches)

This trigger will build all PRs to check for Docker errors without deploying them.

