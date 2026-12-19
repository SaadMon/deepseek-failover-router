# Multi-Provider LLM Failover Router

A lightweight, self-hosted **FastAPI reverse proxy** that connects
DeepSeek Harness (`dsh`) to multiple OpenAI-compatible AI providers.

It starts with **DeepSeek** and automatically switches to **Gemini** or
**Groq** when the current provider cannot handle a request because of an
invalid API key, insufficient credit, a rate limit, or a network error.

------------------------------------------------------------------------

## Table of Contents

1.  [Project Overview](#1-project-overview)
2.  [Why This Project?](#2-why-this-project)
3.  [How It Works](#3-how-it-works)
4.  [Technologies Used](#4-technologies-used)
5.  [Project Setup](#5-project-setup)
6.  [Connect DeepSeek Harness](#6-connect-deepseek-harness)
7.  [Security Notes](#7-security-notes)

------------------------------------------------------------------------
<img src="docs/failover_router.png"/>
## 1. Project Overview

The **Multi-Provider LLM Failover Router** is a small local server that
sits between DeepSeek Harness and your AI providers.

Instead of configuring DeepSeek Harness to communicate directly with one
provider, you configure it to communicate with this router. The router
chooses which provider receives each request.

### Supported providers

  Provider   Role
  ---------- ------------------
  DeepSeek   Primary provider
  Gemini     First fallback
  Groq       Second fallback

> **Important:** The router can only use providers for which you have
> configured valid API credentials.

## 2. Why This Project?

DeepSeek Harness normally uses one API key for each provider
configuration. If that provider becomes unavailable, your request may
fail and you may need to change the credentials or provider manually.

Common API errors include:

  HTTP status     Meaning                          Router behavior
  --------------- -------------------------------- -----------------------
  `401`           Invalid or expired API key       Try the next provider
  `402`           Insufficient balance or credit   Try the next provider
  `429`           Rate limit reached               Try the next provider
  Network error   Provider cannot be reached       Try the next provider

This project automates that switching process.

### Main goals

-   **Automatic failover:** Move to another provider when the current
    one fails for a configured reason.
-   **Local control:** Run the router on your own computer.
-   **Simple architecture:** Use a small Python application instead of a
    large routing platform.
-   **Credential safety:** Read API keys from environment variables
    rather than storing them in the source code.

## 3. How It Works

### Architecture

``` text
                 Chat request
DeepSeek Harness ───────────────► Local Router
                                  127.0.0.1:4000/v1
                                         |
                                         v
                                  Try DeepSeek
                                         |
                              Failure?    |    Success?
                                  |       |       |
                                  v       |       v
                              Try Gemini  |    Return response
                                  |
                              Failure?
                                  |
                                  v
                               Try Groq
                                  |
                         Success or final error
```

The providers are tried in the order configured in the router.

### Request flow

1.  **DeepSeek Harness sends a request.**\
    It sends a chat-completion request to `http://127.0.0.1:4000/v1`,
    using the OpenAI-compatible API format.

2.  **The router receives the request.**\
    `router.py` reads the incoming request and prepares it for the
    selected provider.

3.  **The router adapts the request.**\
    Some providers do not support exactly the same request fields. The
    router can remove or adjust incompatible fields before forwarding
    the request.

4.  **The primary provider is tried.**\
    The router sends the request to DeepSeek first.

5.  **Failover happens when necessary.**\
    If DeepSeek returns a configured failure status (`401`, `402`, or
    `429`), or a network error occurs, the router tries Gemini. If
    Gemini also fails for a configured reason, it tries Groq.

6.  **The response is returned.**\
    The first successful provider response is sent back to DeepSeek
    Harness. If every provider fails, the router returns an error.

> **Note:** Failover behavior depends on how `router.py` handles each
> status code and exception. Other errors, such as invalid request data,
> should not automatically be treated as provider availability problems.

## 4. Technologies Used

  Technology     Purpose
  -------------- --------------------------------------------------
  **Python 3**   Main programming language
  **FastAPI**    Creates the router's HTTP API
  **Uvicorn**    Runs the FastAPI application
  **HTTPX**      Sends asynchronous HTTP requests to AI providers

### What does each technology do?

-   **FastAPI:** Defines the API endpoint that receives requests from
    DeepSeek Harness.
-   **Uvicorn:** Starts the local web server so other applications can
    send requests to it.
-   **HTTPX:** Forwards requests from the router to DeepSeek, Gemini, or
    Groq.
-   **Python:** Contains the routing logic, provider configuration, and
    failover process.

## 5. Project Setup

Follow these steps to run the project locally.

### Prerequisites

Before starting, make sure you have:

-   Python 3 installed.
-   Git installed.
-   An API key for each provider you want to use.
-   A terminal (PowerShell on Windows, or a shell on Linux/macOS).

### Step 1 --- Clone the repository

Replace `<your-username>` with your GitHub username.

``` bash
git clone https://github.com/<your-username>/deepseek-failover-router.git
cd deepseek-failover-router
```

### Step 2 --- Create a virtual environment

A virtual environment keeps this project's Python packages separate from
other Python projects.

**Windows (PowerShell):**

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

When the environment is active, your terminal usually displays
`(.venv)`.

### Step 3 --- Install dependencies

With the virtual environment activated, run:

``` bash
pip install fastapi uvicorn httpx
```

### Step 4 --- Configure API keys

The router reads provider credentials from environment variables.

**Do not write real API keys directly inside `router.py` or commit them
to GitHub.**

The project can include an `.env.example` file to document the required
variable names. The commands below set environment variables for the
current terminal session.

**Windows (PowerShell):**

``` powershell
$env:DEEPSEEK_API_KEY="your-deepseek-api-key"
$env:GEMINI_API_KEY="your-gemini-api-key"
$env:GROQ_API_KEY="your-groq-api-key"
```

**Linux / macOS:**

``` bash
export DEEPSEEK_API_KEY="your-deepseek-api-key"
export GEMINI_API_KEY="your-gemini-api-key"
export GROQ_API_KEY="your-groq-api-key"
```

Replace the example values with your own API keys. You only need to
configure the providers you intend to use, provided the application
handles missing keys correctly.

> **Reminder:** Environment variables set this way are generally
> available only to the current terminal session and processes started
> from it.

### Step 5 --- Start the router

From the project directory, with the virtual environment activated and
the API keys configured, run:

``` bash
uvicorn router:app --host 127.0.0.1 --port 4000
```

If the application starts successfully, the router will listen locally
at:

``` text
http://127.0.0.1:4000
```

The OpenAI-compatible API base URL is:

``` text
http://127.0.0.1:4000/v1
```

Keep this terminal window open while using the router.

## 6. Connect DeepSeek Harness

Once the router is running, configure DeepSeek Harness to send requests
to it.

Open:

**Settings → Models → Add a custom provider**

Use the following configuration:

  Setting        Value
  -------------- ----------------------------
  Provider ID    `deepseek-router`
  Base URL       `http://127.0.0.1:4000/v1`
  API protocol   `openai-completions`
  API key        `local`
  Model ID       `auto-router`

### Why use `local` as the API key?

DeepSeek Harness may require an API key field even though the router is
running locally.

In this configuration, `local` is only a placeholder accepted by the
client. The router should use the actual provider API keys stored in its
environment variables.

### Test the connection

1.  Make sure the router is running.
2.  Save the custom provider configuration in DeepSeek Harness.
3.  Select the `auto-router` model.
4.  Send a simple test prompt.
5.  Check the router's terminal output to see whether the request was
    received and which provider handled it.

## 7. Security Notes

API keys are sensitive credentials. Protect them carefully.

### Recommended practices

-   Keep `.env` out of version control.
-   Keep `.venv/` and `__pycache__/` out of version control.
-   Read credentials at runtime using `os.getenv(...)`.
-   Never publish API keys in source code, screenshots, logs, or GitHub
    commits.
-   Use a `.gitignore` file to exclude sensitive and generated files.

Example `.gitignore`:

``` gitignore
.venv/
__pycache__/
.env
*.py[cod]
```

### If an API key is exposed

If you accidentally publish an API key:

1.  Revoke or disable the exposed key in the provider's dashboard.
2.  Generate a replacement key.
3.  Update the environment variable on your computer.
4.  Review your repository history and logs for other exposed
    credentials.

------------------------------------------------------------------------

## Project Summary

The Multi-Provider LLM Failover Router provides one local API endpoint
for multiple AI providers.

DeepSeek Harness sends requests to the router, and the router manages
provider selection and failover. This makes it easier to continue
working when a provider reaches a configured limit or becomes
temporarily unavailable.

**One endpoint. Multiple providers. Automatic failover. Local control.**
