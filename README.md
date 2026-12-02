# Coding Best Practices for Open Source Software

Coding Best Practices for Open Source Software Action

## Execute on the CLI

The distribution is named `osslens` and requires Python 3.11 or newer. After it
has been published to PyPI, install and run it with:

```bash
uv tool install osslens
osslens --help
```

Alternatively, install it in an activated virtual environment with
`python -m pip install osslens`. It can also be executed as
`python -m osslens`. The existing `python -m coding_best_practices_for_oss`
and `coding-best-practices-for-oss` entry points remain available.

To install from a checkout before publication:

```bash
uv sync --extra dev
uv run osslens --help
```

For release instructions, see [Build and publish to PyPI](#build-and-publish-to-pypi).

Alternatively, the tool may also be executed locally using a container with pre-installed dependencies, see below.

### Options

Use `osslens --help` to obtain the detailed help:

```
usage: osslens [-h] [--path-to-check PATH_TO_CHECK] [--output-file OUTPUT_FILE] [--output-format {text,generic,sarif}] [--default-anchor-file DEFAULT_ANCHOR_FILE] [--config-file CONFIG_FILE] [--rules RULES] [--fail-on-issues]
                                     [--verbose] [--version]

Check whether a project complies with Open Source Coding Best Practices.

options:
  -h, --help            show this help message and exit
  --path-to-check PATH_TO_CHECK
                        directory to check (default: .)
  --output-file OUTPUT_FILE
                        report file to write (default: coding-best-practices-report.json)
  --output-format {text,generic,sarif}
                        report format (default: text)
  --default-anchor-file DEFAULT_ANCHOR_FILE
                        file the issues that are not tied to a source file point at (default: coding-best-practices-issues.md)
  --config-file CONFIG_FILE
                        YAML file for enabling/disabling and configuring rules, categories and dependencies
  --rules RULES         comma-separated list of the IDs of the rules to execute (e.g. LNG002,DOC001), default: all the enabled rules
  --fail-on-issues      exit with a non-zero status when issues are found
  --verbose             enable debug logging
  --version             show program's version number and exit
```


### Example Execution

Instructions for executing the library from the repository root folder:

```bash
# Create and activate a local virtual environment
python3 -m venv venv
. venv/bin/activate

# Install the dependencies (see pyproject.toml)
pip install -e .

# Adapt the configuration file as necessary:
# examples/sample-config.yaml

# Configure `AI_MODEL` variables to apply rules relying on an AI model.
# The provider must expose an [OpenAI SDK](https://developers.openai.com/api/docs/libraries) compatible endpoint.
# Example:
export AI_MODEL_PROVIDER=Anthropic
export AI_MODEL_BASE_URL=https://api.anthropic.com/v1
export AI_MODEL_API_KEY=...
export AI_MODEL_NAME=claude-sonnet-4.6

osslens --path-to-check /path/to/project --config-file examples/sample-config.yaml
```

## Build and publish to PyPI

These steps use `uv` to build and publish, but users do not need `uv` to
install the package. They assume Bash on Linux or macOS, Git, Python 3.11 or
newer, and [uv installed](https://docs.astral.sh/uv/getting-started/installation/).
Publishing also requires a [PyPI account](https://pypi.org/account/register/)
and permission to publish `osslens`. For the first release, check that the
name is available; if it is already owned by someone else, do not publish
under that name. Building does not publish anything.

1. **Start from a clean clone** of a revision containing the release changes:

   ```bash
   git clone https://github.com/EOEPCA/coding-best-practices-for-oss-action.git
   cd coding-best-practices-for-oss-action
   # If necessary, check out the release branch or tag here.
   git status --short
   ```

2. **Choose and verify the version.** The package version is maintained as
   `__version__` in
   [`src/coding_best_practices_for_oss/__init__.py`](src/coding_best_practices_for_oss/__init__.py).
   `pyproject.toml` uses setuptools' standard dynamic-version configuration to
   read it from there, keeping a single source of truth. Before a new release,
   update `__version__` to a version not previously uploaded to PyPI, run
   `uv lock`, and commit the version and lockfile changes. PyPI does not allow
   an uploaded distribution filename to be reused, even after deletion.

   ```bash
   VERSION=$(PYTHONPATH=src python3 -c 'from coding_best_practices_for_oss import __version__; print(__version__)')
   echo "Building osslens $VERSION"
   uv lock --check
   uv sync --locked --extra dev
   uv run --locked --extra dev pytest
   ```

   Resolve any test failures before publishing. See
   [PyPI's publishing guide](https://docs.pypi.org/publishing/publishing-to-pypi/)
   for account and release requirements.

3. **Build and check the distributions.** A clean clone should not have old
   files in `dist/`; inspect the output before uploading. The commands below
   select this version's source distribution and universal wheel explicitly.

   ```bash
   uv build --no-sources
   ls -lh dist/

   RELEASE_VENV=$(mktemp -d)
   python3 -m venv "$RELEASE_VENV"
   "$RELEASE_VENV/bin/python" -m pip install "dist/osslens-$VERSION-py3-none-any.whl"
   "$RELEASE_VENV/bin/osslens" --version
   "$RELEASE_VENV/bin/python" -m osslens --help
   ```

   The temporary environment can be removed after the checks. The wheel
   installation also fetches the runtime dependencies from PyPI.

4. **Optionally rehearse on TestPyPI.** TestPyPI is separate from PyPI and
   requires its own [account](https://test.pypi.org/account/register/), API
   token and permission to use the name. Create a token in TestPyPI account
   settings. Enter it at the silent prompt; do not put tokens in source
   control, command history or the README.

   ```bash
   read -r -s -p "TestPyPI API token: " UV_PUBLISH_TOKEN; echo
   export UV_PUBLISH_TOKEN
   uv publish --publish-url https://test.pypi.org/legacy/ \
     --check-url https://test.pypi.org/simple/ \
     "dist/osslens-$VERSION.tar.gz" "dist/osslens-$VERSION-py3-none-any.whl"
   unset UV_PUBLISH_TOKEN
   ```

   To test the uploaded wheel, reuse the temporary environment above: its
   dependencies came from PyPI, not TestPyPI. Uninstall the local wheel, then
   install the exact version from TestPyPI without resolving dependencies
   there:

   ```bash
   "$RELEASE_VENV/bin/python" -m pip uninstall -y osslens
   "$RELEASE_VENV/bin/python" -m pip install --index-url https://test.pypi.org/simple/ \
     --no-deps --only-binary=:all: "osslens==$VERSION"
   "$RELEASE_VENV/bin/osslens" --version
   ```

   See the [TestPyPI guide](https://packaging.python.org/en/latest/guides/using-testpypi/);
   do not combine indexes with `--extra-index-url` for this check.

5. **Publish to PyPI.** Create a PyPI API token in account settings. For a
   first upload of a new project an account-scoped token is needed; afterwards,
   prefer a token scoped to the `osslens` project. Enter the PyPI token, not the
   TestPyPI token, at the prompt:

   ```bash
   read -r -s -p "PyPI API token: " UV_PUBLISH_TOKEN; echo
   export UV_PUBLISH_TOKEN
   uv publish "dist/osslens-$VERSION.tar.gz" "dist/osslens-$VERSION-py3-none-any.whl"
   unset UV_PUBLISH_TOKEN
   ```

   Check the release at `https://pypi.org/project/osslens/`, then verify
   installation from PyPI in a fresh environment:

   ```bash
   PYPI_VENV=$(mktemp -d)
   python3 -m venv "$PYPI_VENV"
   "$PYPI_VENV/bin/python" -m pip install --index-url https://pypi.org/simple/ "osslens==$VERSION"
   "$PYPI_VENV/bin/osslens" --version
   ```

   PyPI may take a short time to make a new release visible. Publishing from
   CI can instead use [trusted publishing](https://docs.pypi.org/trusted-publishers/),
   which avoids a long-lived API token.


## Execute as a Containerised CLI Tool

The tool is available as a pre-built Docker image with all its dependencies installed.

Refer to Docker Hub for the latest available version (tagged with either a date or a version number): https://hub.docker.com/r/eoepca/coding-best-practices-for-oss

The tool uses environment variables for its high-level configuration, and a configuration file for a refined control of the rules to be applied.

Environment variables:

|        Name         |                             Description                             |              Default              |
| ------------------- | ------------------------------------------------------------------- | --------------------------------- |
| PATH_TO_CHECK       | Relative to /github/workspace                                       | .                                 |
| OUTPUT_FILE         | Report file name                                                    | coding-best-practices-report.json |
| OUTPUT_FORMAT       | Report format: 'text' (human readable), 'generic' (SonarQube compatible) or 'sarif'     | text          |
| DEFAULT_ANCHOR_FILE | Default anchor file, used for issues not related to a specific file | coding-best-practices-issues.md   |
| CONFIG_FILE         | Rules configuration file                                            | examples/sample-config.yaml       |
| RULES               | Comma-separated IDs of the rules to execute (e.g. LNG002,DOC001)    | (all the enabled rules)           |
| VERBOSE             | Enable debug logging: 'true', 'false'                               | false                             |
| AI_MODEL_ENABLED    | Whether an independent AI model must be used                        | true                              |
| AI_MODEL_PROVIDER   | AI model provider name (free string)                                | Ollama                            |
| AI_MODEL_BASE_URL   | AI model service endpoint                                           | http://hostname:11434/v1          |
| AI_MODEL_API_KEY    | AI model API key (any string for Ollama)                            | ollama                            |
| AI_MODEL_NAME       | AI model name                                                       | llama3                            |


If AI model integration is disabled, the rules that rely on this are automatically disabled.

Example configuration for major AI model providers:

|               Anthropic / Claude               |
| ---------------------------------------------- |
| AI_MODEL_PROVIDER=Anthropic                    |
| AI_MODEL_BASE_URL=https://api.anthropic.com/v1 |
| AI_MODEL_API_KEY=\<key\>                       |
| AI_MODEL_NAME=claude-sonnet-4.6                |

|              OpenAPI / ChatGPT              |
| ------------------------------------------- |
| AI_MODEL_PROVIDER=OpenAPI                   |
| AI_MODEL_BASE_URL=https://api.openai.com/v1 |
| AI_MODEL_API_KEY=\<key\>                    |
| AI_MODEL_NAME=gpt-4o                        |

|                              Google / Gemini                              |
| ------------------------------------------------------------------------- |
| AI_MODEL_PROVIDER=Google                                                  |
| AI_MODEL_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai |
| AI_MODEL_API_KEY=\<key\>                                                  |
| AI_MODEL_NAME=models/gemini-2.5-flash                                     |

|               Microsoft / Copilot / Azure               |
| ------------------------------------------------------- |
| AI_MODEL_PROVIDER=Microsoft                             |
| AI_MODEL_BASE_URL=https://models.inference.ai.azure.com |
| AI_MODEL_API_KEY=\<key\>                                |
| AI_MODEL_NAME=                                          |


### Setup

The Docker image includes a script that may be used to generate the environment file `setup.env`:

```bash
docker run --rm -it \
  -v .:/github/workspace  \
  --entrypoint /app/makeenv.sh \
  eoepca/coding-best-practices-for-oss:<tag>
```

This commands generates a `setup.env` file in the current directory with owner ID=1000 and group ID=100.

If this is not appropriate, specific user and group IDs may be provided.

For example, use the following commant to generate a file owned by the current user:

```bash
docker run --rm -it \
  -u $(id -u):$(id -g) \
  -v "$(pwd):/github/workspace"  \
  --entrypoint /makeenv.sh \
  coding-best-practices-for-oss:2026-10-19
```

The script asks for the variables one by one, then generates the `setup.env` file:

```
=== Environment Variables Configuration Generator ===
Documentation: https://github.com/EOEPCA/coding-best-practices-for-oss-action/
Press ENTER to accept the [default] value.

Path to check (relative to /github/workspace) [.]: 
Report format (text|generic|sarif) [text]: 
Report file name [coding-best-practices-report.txt]: 
Default anchor file [coding-best-practices-issues.md]: 
Configuration file [examples/sample-config.yaml]: 

Do you want to enable verbose logging? (y/N): 

Do you want to enable AI integration? (y/N): y

--- AI Model Configuration ---
AI model provider (free name) [Ollama]: 
AI model base URL [http://hostname:11434/v1]: 
AI model API key []: ollama
AI model name [llama3]: qwen2.5-coder:14B

✅ Environment configuration saved to 'setup.env'.
To use the variables in a container, add the '--env-file' parameter:
   docker run --env-file setup.env <OPTIONS> <IMAGE_NAME>
```

When the script is re-executed, it detects the presence of the `setup.env` file and proposes the values stored in it as default values.

Generated `setup.env` file:

```bash
# Generated Environment Variables
PATH_TO_CHECK=.
OUTPUT_FORMAT=text
OUTPUT_FILE=coding-best-practices-report.txt
DEFAULT_ANCHOR_FILE=coding-best-practices-issues.md
CONFIG_FILE=examples/sample-config.yaml
VERBOSE=false
AI_MODEL_ENABLED=true
AI_MODEL_PROVIDER=Ollama
AI_MODEL_BASE_URL=http://hostname:11434/v1
AI_MODEL_API_KEY=ollama
AI_MODEL_NAME=qwen2.5-coder:14B
```

### Execution

Execute the following command to analyse source code, replacing `<path-to-source-code>` as appropriate:

```bash
docker run --rm -it \
  --env-file setup.env \
  -v "<path-to-source-code>:/github/workspace"  \
  coding-best-practices-for-oss:2026-10-19
```

### Example Execution

Output of the validation tool when applied to its own source code (`PATH_TO_CHECK=src`):

```
2026-10-19 17:02:25  INFO    Loaded configuration file: examples/sample-config.yaml
2026-10-19 17:02:26  INFO    Checking /github/workspace/src with 9 project rule(s) and 0 file rule(s)
2026-10-19 17:02:26  INFO    [DOC001] ❌ README (md, rst, txt) file missing in folder src
2026-10-19 17:02:26  INFO    [DOC004] ❌ Python CLI script must provide help: coding_best_practices_for_oss/__main__.py: Python script appears to be a CLI entry point but no --help support was detected (no argparse/click usage, and no manual '--help' handling found).
2026-10-19 17:02:26  INFO    [DOC004] ✅ Python CLI script provides help: coding_best_practices_for_oss/cli.py
2026-10-19 17:02:26  INFO    [DOC004] ✅ Python CLI script provides help: coding_best_practices_for_oss/rules/documentation/python_script_help.py
2026-10-19 17:02:26  INFO    [LNG002] Found 41 files; will scan them in chucks with --max-files=20
2026-10-19 17:02:39  INFO    [LNG001] ✅ No exotic languages used in src: JSON (popular), Python (popular)
2026-10-19 17:02:39  INFO    [LNG002] Found 41 files; will scan them in chucks with --max-files=20
2026-10-19 17:02:39  INFO    [LNG002] Detected 2 different languages used in 'src'
2026-10-19 17:02:39  INFO    [LNG002] ✅ Too Many Languages: Identified 2 different languages in 'src' (fine): JSON, Python
Keeping this 'print()' call for testing purpose
2026-10-19 17:02:39  INFO    [RES001] ❌ Found 11 print()/pprint() usage(s):
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:248:9 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:253:5 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:254:5 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:255:5 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:256:5 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:257:5 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:258:5 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:259:5 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:262:9 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/documentation/python_script_help.py:264:13 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES001] coding_best_practices_for_oss/rules/resilience/ban_print.py:38:13 [ruff T201] `print` found
2026-10-19 17:02:39  INFO    [RES002] ❌ Found 11 except blocks without logging
2026-10-19 17:02:39  INFO    [RES003] ❌ Found 2 mishandled exceptions:
2026-10-19 17:02:39  INFO    [RES003] coding_best_practices_for_oss/core/registry.py:27:16 [ruff BLE001] Do not catch blind exception: `Exception`
2026-10-19 17:02:39  INFO    [RES003] coding_best_practices_for_oss/core/registry.py:64:16 [ruff BLE001] Do not catch blind exception: `Exception`
2026-10-19 17:02:39  INFO    Done: 28 issue(s) found by 9 rule(s) on 34 file(s) in 13.55s
2026-10-19 17:02:39  INFO    Successfully saved: coding-best-practices-report.txt
```

Detailed information about each rule and each detected issue can be found in the generated report (by default: `coding-best-practices-report.txt`).


## Execute as a GitHub Action

In this example GitHub workflow fragment, the tool is applied on the full content of the repository.
GitHub Variables and Secret are used to set the AI model variables.

When executed in a terminal (see above), a textual, human readable, output is preferred, however the `generic` format should be used when executed in a GitHub workflow, as this produces a report that may be submitted to SonarQube.

See `action.yaml` for the definition and default values of the GitHub Action input variables.

```yaml
#...

jobs:
  analyze-and-report:
    runs-on: ubuntu-latest

    # ...

    steps:
      # Apply Coding Best Practices for Open Source Software
      - name: Coding Best Practices for OSS
        uses: EOEPCA/coding-best-practices-for-oss-action@main
        with:
          path-to-check: '.'
          output-file: 'reports/coding-best-practices-report.json'
          output-format: 'generic'
          default-anchor-file: 'backend/coding-best-practices-issues.md'
          config-file: 'examples/sample-config.yaml'
          verbose: 'false'
          ai-model-provider: '${{ vars.CBP4OSS_AI_MODEL_PROVIDER }}'
          ai-model-base-url: '${{ vars.CBP4OSS_AI_MODEL_BASE_URL }}'
          ai-model-api-key: '${{ secrets.CBP4OSS_AI_MODEL_API_KEY }}'
          ai-model-name: '${{ vars.CBP4OSS_AI_MODEL_NAME }}'
```
