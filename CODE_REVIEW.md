# Code Review Findings

This document contains findings from a comprehensive code review of SimpleESI.

---

## HIGH SEVERITY (Fix Immediately)

### 1. Token file permissions not set
- **File**: `simpleesi/client.py:357-366`
- **Problem**: When saving `token.json`, no file permissions are set. On Unix systems, this creates a world-readable file containing OAuth tokens.
- **Fix**: Set restrictive permissions after creating the file:
```python
import stat
os.chmod(self._token_file, stat.S_IRUSR | stat.S_IWUSR)  # 0o600 (owner read/write only)
```

>> USER COMMENT: this will break any code running in automated workflows like chron jobs won't it. Let's add a brief note to the user that we leave token.json unrestricted so that the code can be run by automated chron jobs. We should warn that tokens should only be be saved to secure environments. If using a token on a shared computer, consider adding this check. Make sure we handle permissions errors gracefully with specific explanations.  


### 2. Race condition in token loading
- **File**: `simpleesi/client.py:339-356`
- **Problem**: Between checking if file exists and reading it, another process could delete the file, causing unhandled `FileNotFoundError`.
- **Fix**: Add `FileNotFoundError` to the exception handling in `_load_token()`, return `None` if file disappears.



### 3. No timeout on token refresh
- **File**: `simpleesi/client.py:372-376`
- **Problem**: `oauth.refresh_token()` has no timeout parameter, so it could hang indefinitely.
- **Fix**: Add `timeout=REQUEST_TIMEOUT` to the `refresh_token()` call.

---

## MEDIUM SEVERITY (Should Fix Soon)

### 4. No timeout on `fetch_token()`
- **File**: `simpleesi/client.py:439-443`
- **Problem**: The `fetch_token()` call in `_authorize()` has no timeout, could hang indefinitely.
- **Fix**: Add `timeout=REQUEST_TIMEOUT` to the call.

### 5. Whitespace-only credentials pass validation
- **File**: `simpleesi/client.py:147-173`
- **Problem**: `_validate_client_id()` and `_validate_secret_key()` check if parameter is truthy, then strip whitespace. If someone passes `"   "` (only whitespace), it passes the initial check but becomes empty after stripping.
- **Fix**: Validate after stripping:
```python
stripped = client_id.strip()
if not stripped:
    raise ConfigurationError.missing_client_id()
return stripped
```

### 6. Global environment variable pollution
- **File**: `simpleesi/client.py:237-280`
- **Problem**: `_configure_transport_security()` sets `os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"` globally, affecting all code in the process. Multiple SimpleESI instances with different callbacks could have unintended security implications.
- **Fix**: Document this behavior prominently in the docstring and consider logging a warning.

>> USER COMMENT: We do this deliberately because the user would otherwise have to configure a https server. However, a prominent warning in the docstring is a appropriate along with a reminder to never use this in a production environment.

### 7. Example references unclear `.env` path
- **File**: `simpleesi/examples/simple_example.py:8,26-27,41`
- **Problem**: Example says "Copy .env.example to .env" but doesn't specify where. The `.env.example` is in `simpleesi/examples/` but `load_dotenv()` looks in the current working directory.
- **Fix**: Add clarifying comment that `.env` should be created in the user's project root, not copied from the package.

>> USER COMMENT: Users will be using this as a library, so access to the source code is buried deep in the source code. Let's create a function to generate a sample .env.example file in the project root, but explain how to just create one on their own. 

### 8. Token refresh error doesn't specify token file location
- **File**: `simpleesi/exceptions.py:177-192`
- **Problem**: "Delete your token.json file and re-authorize" doesn't tell users where the file is located.
- **Fix**: Update message to say "Delete your token file (default: token.json in current directory)" or include actual path if available.

### 9. Invalid scopes error doesn't show actual value
- **File**: `simpleesi/exceptions.py:130-144`
- **Problem**: Error shows `f"Invalid scopes format: {type(scopes).__name__}"` but doesn't show the actual value passed.
- **Fix**: Include `repr(scopes)` in error message (truncated to reasonable length).

>> USER COMMENT: Add advise to users that they can find and edit all the scopes enabled for their application at https://developers.eveonline.com/applications

---

## LOW SEVERITY (Nice to Have)

### 10. Broad exception handling in `get_character_id()`
- **File**: `simpleesi/client.py:618-667`
- **Problem**: Catches `Exception` and silently returns `None`, making debugging difficult.
- **Fix**: Log the actual exception: `logger.debug("Failed to extract character ID: %s", e, exc_info=True)`

### 11. `delete_token()` can't distinguish failure modes
- **File**: `simpleesi/client.py:585-593`
- **Problem**: Returns `False` for both "no file exists" and "delete failed with OSError".
- **Fix**: Consider raising `TokenStorageError` on actual failures, or document the behavior clearly.

### 12. Overly verbose docstrings
- **File**: `simpleesi/client.py:60-93,103-131`
- **Problem**: Class and `__init__` docstrings are extremely long (58+ lines), making code harder to navigate.
- **Fix**: Trim to essential information. Move detailed guides to separate documentation.

>> USER COMMENT: maybe trim these a little bit, but make sure they remain useful to the user.

### 13. GitHub URL may be incorrect
- **File**: `simpleesi/__init__.py:33`
- **Problem**: URL shows `"github.com/simpleesi/simpleesi"` - verify this is correct.
- **Fix**: Update to actual repository URL.

>> USER COMMENT: The correct url is https://github.com/OrthelT/simpleesi

### 14. Help text doesn't explain where to find scopes
- **File**: `simpleesi/help.py:16,51`
- **Problem**: Shows example scope but doesn't explain where users can find the full list.
- **Fix**: Add: "Find available scopes at: https://developers.eveonline.com/applications"

>> USER COMMENT: REVISE to "Find *and edit* available scopes..." See comment to Recommendation #9.

### 15. `get_character_id()` could cache result
- **File**: `simpleesi/client.py:618-667`
- **Problem**: Re-decodes JWT on every call. Character ID doesn't change for a given token.
- **Fix**: Cache the character ID after first decode, invalidate on token change.

>> USER COMMENT: I'm all for performance enhancements, but this is a lightweight operation and may not be worth adding the complexity and potential additional failure surface of a caching mechanism. 
---

## Notes

See User Comments above. Proceed with implementation according to these comments. Use your best judgement. Just report back with how you decided to handle any suggestions that are ambiguous. If you anticipate you need any permissions, please request them now. Otherwise you may proceed with all edits and tool calls. I will be away from the computer and will review your work when you return.   

