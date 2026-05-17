# Contributing to Multi-Container FastAPI Project

Thank you for your interest in contributing! This guide will help you get started, whether you're fixing a typo or adding a major feature.

---

## Table of Contents
- [Code of Conduct](#code-of-conduct)
- [How to Contribute](#how-to-contribute)
- [Setting Up Your Development Environment](#setting-up-your-development-environment)
- [Making Changes](#making-changes)
- [Testing Your Changes](#testing-your-changes)
- [Submitting a Pull Request](#submitting-a-pull-request)
- [Good First Issues](#good-first-issues)
- [Project Conventions](#project-conventions)

---

## Code of Conduct

- Be respectful and constructive
- Help others learn (this project is beginner-friendly!)
- Explain your reasoning in issues and PRs
- No harassment or discrimination of any kind

---

## How to Contribute

You can contribute in many ways:

| Type | What You Can Do |
|------|-----------------|
| **Bug Reports** | Found something broken? Open an issue with steps to reproduce |
| **Documentation** | Fix typos, improve explanations, add examples |
| **Bug Fixes** | Fix a known issue (check `PROBLEMS_TO_FIX_AND_FUTURE_IMPROVEMENTS.md`) |
| **New Features** | Add something from the "Future Improvements" list |
| **Code Review** | Review other people's pull requests |
| **Questions** | Ask questions in issues - they help everyone learn |

---

## Setting Up Your Development Environment

### 1. Fork and Clone

```powershell
# Fork the repo on GitHub, then clone your fork
git clone https://github.com/YOUR-USERNAME/multi-container-fastapi.git
cd multi-container-fastapi
```

### 2. Install Podman

Follow the [installation guide in README.md](README.md#step-1-install-podman).

### 3. Install Python Dependencies (for local testing)

```powershell
cd api
pip install -r requirements.txt
pip install pytest pytest-asyncio httpx
```

### 4. Start the Project

```powershell
cd podman
.\setup.ps1
```

### 5. Verify Everything Works

```powershell
.\test-crud.ps1
```

You should see **22 passed, 0 failed**.

---

## Making Changes

### 1. Create a Branch

Always work on a branch, never on `main`:

```powershell
git checkout -b feature/your-feature-name
# or
git checkout -b fix/issue-you-are-fixing
```

**Branch naming conventions:**
- `feature/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation changes
- `refactor/description` - Code improvements without behavior changes

### 2. Make Your Changes

Edit the files you need to change. Some tips:

- **Keep changes focused** - One PR should solve one problem
- **Follow existing code style** - Look at how similar code is written
- **Add comments** - Explain "why", not "what" (the code shows what)
- **Update docs** - If you change behavior, update the README

### 3. Test Your Changes

```powershell
# Run the full test suite
cd podman
.\test-crud.ps1

# Run Python unit tests
cd api
python -m pytest tests/ -v
```

### 4. Rebuild Images (if you changed Containerfiles or dependencies)

```powershell
cd podman
podman-compose down
podman-compose up -d --build
```

---

## Testing Your Changes

### Understanding the Test Suite

The project has two types of tests:

1. **Python unit tests** (`api/tests/`) - Test individual functions and endpoints
2. **Integration tests** (`podman/test-crud.ps1`) - Test the full system with all containers running

### When to Run Each Test

| Situation | Run This |
|-----------|----------|
| You changed Python code in `api/` | Both |
| You changed container configs | Integration tests |
| You changed Nginx config | Integration tests |
| You changed Kubernetes manifests | Manual testing with `kubectl` |
| Documentation only | Neither (but verify links work) |

### Adding New Tests

If you add a new feature, add tests for it:

```python
# api/tests/test_api.py

@pytest.mark.asyncio
async def test_your_new_feature(client: AsyncClient):
    response = await client.get("/your-new-endpoint")
    assert response.status_code == 200
    assert "expected_field" in response.json()
```

---

## Submitting a Pull Request

### 1. Commit Your Changes

```powershell
git add .
git commit -m "type: brief description

Longer explanation of what changed and why.
Include any relevant issue numbers."
```

**Commit message format:**
```
type: description

body (optional)
```

**Types:**
- `feat` - New feature
- `fix` - Bug fix
- `docs` - Documentation
- `refactor` - Code improvement
- `test` - Test changes
- `chore` - Maintenance tasks

**Examples:**
```
fix: resolve Celery task name mismatch

Tasks were registered as 'tasks.*' but API sends 'app.tasks.*'.
Added explicit name parameter to all task decorators.

Closes #42
```

```
docs: add troubleshooting section to README

Helps new users diagnose common issues without opening issues.
```

### 2. Push to Your Fork

```powershell
git push origin feature/your-feature-name
```

### 3. Open a Pull Request

1. Go to the original repository on GitHub
2. Click "Compare & pull request"
3. Fill in the PR template:
   - **What** does this PR do?
   - **Why** is this change needed?
   - **How** did you test it?
4. Link any related issues

### 4. Respond to Review Feedback

A maintainer will review your PR. They may:
- Ask questions about your approach
- Request changes
- Suggest improvements

This is normal! Respond politely and make the requested changes.

---

## Good First Issues

Look for issues labeled `good-first-issue` or `beginner-friendly`. Here are some starter tasks:

### Documentation
- [ ] Fix typos or unclear explanations
- [ ] Add more examples to the README
- [ ] Create a video tutorial
- [ ] Translate documentation to another language

### Code
- [ ] Add more test cases
- [ ] Add docstrings to functions that don't have them
- [ ] Improve error messages
- [ ] Add input validation to endpoints

### Infrastructure
- [ ] Add a `docker-compose.yml` for Docker users
- [ ] Add pre-commit hooks
- [ ] Add a seed data script for quick demos

---

## Project Conventions

### Python Code Style

- Use **4 spaces** for indentation (no tabs)
- Keep lines under **120 characters**
- Use **type hints** for function parameters and return values
- Use **docstrings** for all public functions
- Follow **PEP 8** naming conventions:
  - `snake_case` for variables and functions
  - `PascalCase` for classes
  - `UPPER_CASE` for constants

### File Organization

- One logical concern per file
- Keep files under 200 lines when possible
- Group related files in directories

### Containerfile Conventions

- Use specific base image tags (e.g., `python:3.11-slim`, not `python:latest`)
- Combine `RUN` commands to reduce layers
- Use `.containerignore` to exclude unnecessary files
- Set `ENV` variables for configurable values

### Git Conventions

- **One commit per logical change** - Don't bundle unrelated changes
- **Write clear commit messages** - Explain "why", not "what"
- **Keep PRs small** - Easier to review, faster to merge
- **Rebase before pushing** - Keep history clean

---

## Getting Help

- **Stuck on setup?** Open an issue with your error message
- **Not sure how to implement something?** Ask in the issue or PR
- **Want to discuss an idea?** Open a discussion or issue first

No question is too basic. We were all beginners once!

---

## Thank You

Every contribution matters, no matter how small. Thank you for taking the time to improve this project!
