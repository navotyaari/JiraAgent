## EP-01: Authentication

**Description:** Establish the authentication module for the project.

**Acceptance Criteria:**
- Login endpoint is working
- Tests pass

**Dependencies:** None

---

### TS-01: Implement login endpoint

**Description:** Create a POST /login endpoint that validates user credentials and returns a JWT token.

**Acceptance Criteria:**
- Returns 200 with JWT token on valid credentials
- Returns 401 on invalid credentials

**Dependencies:** None

---

### TS-02: Write login endpoint tests

**Description:** Write unit tests for the login endpoint covering success and failure cases.

**Acceptance Criteria:**
- Happy path test passes
- Error case tests pass

**Dependencies:** TS-01
