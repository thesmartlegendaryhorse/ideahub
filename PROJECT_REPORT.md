# IdeaHub Project Report

**Report status:** Final implementation overview  
**Last updated:** 2026-12-17

## Overview

IdeaHub is a small Flask web application for proposing, reviewing, publishing, discussing, and voting on community ideas. It uses SQLite for persistence and Werkzeug password hashing for local accounts. It also supports Google sign-in, editable member profiles, English/Japanese interface switching, and persistent light/dark themes.

## Latest Features

### Authentication and accounts

- Local registration with username, email, and password validation
- Secure password hashing and session-based login/logout
- Google OAuth 2.0 / OpenID Connect sign-in with verified-email checks
- Automatic linking of a Google identity to an existing email account
- Unique username generation for accounts created through Google
- Member and administrator roles

### Idea lifecycle

- Submit ideas for pending review
- Edit and withdraw owned ideas
- Editing an existing idea resets it to pending, removes featured status, clears publication data, and sends it back for moderation
- Administrators can approve ideas, reject them with a required reason, feature or unfeature them, and archive published ideas
- Status badges expose pending, approved, rejected, and archived states

### Discovery and participation

- Search ideas by title or description
- Filter approved ideas by Project, Event, or Improvement category
- Sort by popularity or most recent publication date
- Featured ideas appear first in popular sorting
- Log in to vote once per idea or withdraw an existing vote
- Cached vote totals remain synchronized through vote and withdraw-vote actions
- Join approved idea discussions by posting comments

### Profiles and interface

- Members can edit their display name, username, biography, and avatar URL
- Usernames remain unique and are validated case-insensitively
- English and Japanese interface labels, with the selection stored in the session
- Light and dark themes, with automatic system-theme detection and local browser preference persistence
- Responsive tables and cards for desktop and mobile layouts
- Custom IdeaHub logo and accessible theme controls

### Administration

- Dedicated role-protected dashboard
- Review pending ideas
- Supply rejection reasons
- Feature or unfeature approved ideas
- Archive approved ideas
- View and delete discussion comments

## Main Features

- Member registration and login
- Google OAuth login
- Editable member profiles
- Idea proposal, editing, withdrawal, and resubmission
- Pending, approved, rejected, and archived idea states
- Single-vote-per-member enforcement
- Comments and comment moderation
- Admin moderation dashboard
- Featured and most-recent/popular idea sorting
- Search and category filtering
- English/Japanese interface switching
- Persistent light/dark themes
- Responsive interface

## Database Design

The SQLite database is stored in `instance/ideahub.sqlite3`.

### `users`

Stores account credentials and profile information:

- `id`: integer primary key
- `email`: unique account email
- `username`: unique display name
- `password`: Werkzeug-generated password hash
- `role`: `member` or `admin`
- `full_name`, `bio`, and `avatar_url`: profile fields
- `google_sub`: unique Google account subject identifier
- `auth_provider`: authentication method, such as `password` or `google`

### `ideas`

Stores proposals and publication state:

- `id`: integer primary key
- `title`, `description`, and `category`
- `author_id`: foreign key to `users.id`
- `votes`: cached approved idea vote count
- `is_featured`: featured state
- `status`: `pending`, `approved`, `rejected`, or `archived`
- `published_at` and `rejection_reason`

### `comments`

Stores discussion entries with foreign keys to both the idea and the author.

### `votes`

Uses `(user_id, idea_id)` as a composite primary key. This prevents the same user from voting twice for the same idea.

### `migrations`

Tracks already-applied migration names and application dates. This table allows startup to safely repeat migration checks without applying each migration twice.

## Automatic Database Migration

SQLite migrations are performed automatically by `init_db()` when Flask starts.

The migration system:

1. Creates the base tables if they do not exist.
2. Creates the `migrations` table.
3. Checks the recorded migration names.
4. Examines `PRAGMA table_info(users)` for required columns.
5. Applies only missing schema changes.
6. Records applied migrations.
7. Creates missing indexes.

The migrations currently added are:

- `001_google_oauth_columns`: adds `google_sub` for Google account identity.
- `002_google_oauth_provider`: adds `auth_provider` with a default of `password`.

A partial unique index prevents two local users from linking the same Google account:

```sql
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_google_sub
ON users(google_sub)
WHERE google_sub IS NOT NULL;
```

Foreign keys are enabled on each database connection with `PRAGMA foreign_keys = ON`. Cascading deletes remove dependent ideas, comments, and votes when users or ideas are deleted.

## Google OAuth

Google login is implemented with Authlib OpenID Connect support.

When Google credentials are configured:

1. The login page displays **Continue with Google**.
2. The app redirects to Google's authorization endpoint.
3. The callback validates the returned account information.
4. The app requires a verified email address.
5. It searches by Google subject (`google_sub`) first, then by email.
6. Existing accounts are linked to the Google subject.
7. New accounts receive a unique generated username and a random unusable password hash.

Password accounts remain supported. If an existing email belongs to a local account, Google login links it rather than creating a duplicate user.

## Google Configuration

1. Create an OAuth 2.0 Web application in Google Cloud Console.
2. Add this authorized redirect URI for local development:

```text
http://127.0.0.1:5000/login/google/callback
```

3. Copy `.env.example` to `.env` and add the Google client credentials.
4. Set `IDEAHUB_SECRET_KEY` to a long random value.
5. Install dependencies:

```bash
venv/bin/python -m pip install -r requirements.txt
```

6. Run the application:

```bash
venv/bin/python app.py
```

Flask's `.env` loading is not enabled automatically in this project. Export variables in the terminal or use a loaded environment manager before starting the app.

Example shell variables:

```bash
export IDEAHUB_SECRET_KEY="replace-with-a-long-random-secret"
export GOOGLE_CLIENT_ID="your-client-id"
export GOOGLE_CLIENT_SECRET="your-client-secret"
```

## Small Security Decisions

- Passwords are hashed instead of stored in plain text.
- Google OAuth uses verified email checks.
- Parameterized SQL statements avoid direct string insertion of user values.
- Authorization queries verify idea ownership before editing or withdrawing content.
- Admin routes verify the session role.
- Seed accounts exist only for local demonstration and should be replaced before deployment.
- Session and secret-key configuration should use environment variables outside source control.

## Reasoning

Automatic migrations were chosen instead of manual database editing because SQLite schemas may already contain project data. Startup migrations preserve existing users and ideas while adding required OAuth fields. Migration names in the database prevent repeat execution.

Google OAuth was added with Authlib because it provides standard OpenID Connect discovery and token handling. Account linking by email is convenient for existing users, while `google_sub` is the stable identifier used for future logins. A random password hash is generated for OAuth-created accounts because the password column is required by the existing schema, and Google users do not need to know a password.

## Validation

Final implementation checks include:

- Python source compilation with `py_compile`
- SQLite startup initialization and automatic migration execution
- Verified storage of `google_sub` and `auth_provider` in the `users` table
- Parameterized database operations for account, idea, vote, and comment records
- Session role checks for member and administrator-only routes
- Owner checks before editing or withdrawing member ideas
- Duplicate-vote prevention through the composite primary key on `votes`
- Case-insensitive uniqueness checks for usernames
- No known Pylance syntax or CSS errors at report time

## Deployment and Security Notes

The application is suitable for demonstration and class/development deployment. Before public internet deployment, add:

- Environment-backed session and secret-key configuration
- CSRF protection for POST forms
- Secure and appropriate cookie settings
- HTTPS and a production WSGI server
- External session storage if needed for a multi-process deployment
- Replacement of seeded demonstration accounts
- Production OAuth credentials and exact callback configuration
- Input and moderation hardening appropriate for exposed public use

## Limitations

- Google credentials must be supplied by the project owner.
- OAuth callback configuration must match the Google Cloud Console exactly.
- Flask's default development server is not intended for production.
- The project does not include server-side CSRF tokens or external session storage.
- The Japanese translation currently covers core navigation and user interface labels; not every dynamic or administration label is translated.
- Seed accounts and sample ideas exist only for local demonstration and should be replaced before deployment.
