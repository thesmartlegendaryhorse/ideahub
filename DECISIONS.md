# IdeaHub Decision Log

**Purpose:** Record major product, technical, and interface decisions made while building and refining IdeaHub.

## Project Decisions

| Date | Decision | Reason | Result / Trade-off |
|---|---|---|---|
| 2026-12-17 | Build the application with Flask, Jinja, and SQLite | These technologies keep the project approachable while providing server-rendered pages and persistent local data | Fast setup and clear page structure, but not intended for a large distributed deployment |
| 2026-12-17 | Use Werkzeug password hashing | Passwords should never be stored in plain text | Secure default for local accounts with a standard Flask ecosystem dependency |
| 2026-12-17 | Use session-based authentication and role checks | Simple member/admin authorization is sufficient for this application | Easy to maintain; requires environment-specific secret management in production |
| 2026-12-17 | Store accounts, ideas, comments, votes, and migrations in SQLite | A self-contained database fits the scale and classroom/demo context | Minimal infrastructure; requires migration planning if the application grows |
| 2026-12-17 | Enforce one vote per member with a `(user_id, idea_id)` composite key | This directly prevents duplicate votes at the database level | Vote actions remain simple and the constraint is enforced consistently |
| 2026-12-17 | Cache idea vote totals in the `ideas` table | It avoids counting vote rows for every feed and detail render | Fast reads require both voting actions to update the cached value transactionally |
| 2026-12-17 | Reset edited published ideas to pending and remove featured/publication state | Edited content should receive moderation again before it returns to the feed | Protects the review workflow, with a short visibility trade-off for authors |
| 2026-12-17 | Support Google OAuth as an optional sign-in method | It improves account convenience without making Google credentials mandatory | Authlib and environment variables are required only when OAuth is enabled |
| 2026-12-17 | Link OAuth identities by verified email and retain `google_sub` | This lets existing local users sign in through Google without duplicate accounts | Email linking is convenient but only performed after Google verification |
| 2026-12-17 | Run startup migrations automatically | Existing SQLite databases should remain usable as the schema evolves | Migration names prevent repeated application, while startup migration checks remain small and predictable |
| 2026-12-17 | Provide English and Japanese interface labels | The project serves a bilingual community and language selection should persist | Session-based selection keeps the language choice without adding database fields |
| 2026-12-17 | Provide persistent light and dark themes | A theme preference improves comfort and should survive reloads | Browser storage holds the preference while the server remains theme-independent |
| 2026-12-17 | Keep the seeded demo accounts in the local database | They make moderation and member workflows easy to demonstrate | Seed credentials must be replaced before any real deployment |
| 2026-12-21 | Keep core pages and routes unchanged while refining shared CSS | Product behavior and page structure are already established; the request is primarily a smoother presentation | UI improvements stay centralized and lower the risk of route or template regressions |
| 2026-12-21 | Make the shared navigation horizontally scroll on small screens | The existing navigation contains many links and must remain usable rather than expanding vertically | All links stay reachable without changing page markup or adding a separate menu framework |
| 2026-12-21 | Improve keyboard focus, touch targets, reduced-motion support, and mobile table overflow | These are low-risk accessibility and responsiveness improvements | The interface becomes easier to use across keyboard, touch, and constrained displays |

## UI/UX Principles

- Preserve the familiar page hierarchy: feed, proposal, account pages, and admin dashboard.
- Keep the core information and controls visible rather than introducing a redesigned navigation system.
- Use shared CSS variables and components so light/dark themes remain consistent.
- Prioritize readable typography, clear spacing, visible status badges, and short interaction feedback.
- Respect `prefers-reduced-motion` and visible `:focus-visible` keyboard states.
- Treat horizontal table overflow as a responsive fallback instead of reducing text until it becomes unreadable.

## UI Changes Applied on 2026-12-21

- Added a skip-navigation link for keyboard users.
- Added browser theme-color metadata.
- Added consistent minimum touch sizes for controls on mobile.
- Changed small-screen navigation to a compact horizontally scrollable bar.
- Reduced mobile main-page and card spacing.
- Improved mobile toolbar and form control sizing.
- Added horizontal table scrolling and safer text wrapping.
- Added hover behavior that disables lift effects on touch devices.
- Added reduced-motion handling for CSS transitions and smooth scrolling.

## Deferred or Future Decisions

- Choose a supported Python floor and document it in `README.md`.
- Add automated integration and browser tests before major deployment.
- Replace demo credentials and enforce a secure deployment secret outside source control.
- Consider pagination or server-side limits as the idea and comment collections grow.
- Consider moving theme or language preferences into a user profile if cross-device persistence becomes necessary.
