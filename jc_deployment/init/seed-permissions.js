/* ---------------------------------------------------------------------------
 * seed-permissions.js
 *
 * One-shot Mongo seeder. Connects with MONGO_URI, opens the `permissions`
 * collection, and inserts a baseline catalog if the collection is empty.
 *
 * Conservative by design:
 *   - Never deletes / updates existing permission docs.
 *   - Bails out (no-op) if the collection already contains any permission.
 *
 * Run via the seed-permissions compose service:
 *   docker compose --profile init run --rm seed-permissions
 *
 * Or one-off:
 *   docker run --rm --env MONGO_URI=... -v ./init:/seed mongo:8.0 \
 *     mongosh "$MONGO_URI" --file /seed/seed-permissions.js
 *
 * NOTE: this file is fed to `mongosh` (the official MongoDB shell). It uses
 * the synchronous `db.<coll>.<op>(...)` API, not the Node driver.
 * ---------------------------------------------------------------------------
 */

(function seedPermissions() {
    const COLLECTION = "permissions";

    if (typeof db === "undefined") {
        print("[seed-permissions] mongosh `db` is undefined — aborting.");
        quit(1);
    }

    const existing = db.getCollection(COLLECTION).countDocuments();
    if (existing > 0) {
        print(`[seed-permissions] ${existing} permissions already exist — skipping seed.`);
        quit(0);
    }

    const now = new Date();
    const docs = [
        {
            key: "add_keywords",
            name: "Add Keywords",
            description: "Create new job-search keywords for the college.",
            role: "college",
            type: "basic",
        },
        {
            key: "delete_keywords",
            name: "Delete Keywords",
            description: "Remove existing job-search keywords from the college.",
            role: "college",
            type: "basic",
        },
        {
            key: "view_referrals",
            name: "View Referrals",
            description: "Browse the referral / alumni contact catalog.",
            role: "all",
            type: "basic",
        },
        {
            key: "message_referrals",
            name: "Message Referrals",
            description: "Send referral messages via the messaging campaigns.",
            role: "all",
            type: "addon",
        },
        {
            key: "view_alerts",
            name: "View Job Alerts",
            description: "Read job-alert digests (in-app and email).",
            role: "all",
            type: "basic",
        },
        {
            key: "bookmark_jobs",
            name: "Bookmark Jobs",
            description: "Save jobs to a personal bookmarks list.",
            role: "student",
            type: "basic",
        },
        {
            key: "view_analytics",
            name: "View Analytics",
            description: "Access personal placement / activity analytics dashboards.",
            role: "all",
            type: "basic",
        },
        {
            key: "add_users",
            name: "Add Users",
            description: "Invite new staff or student accounts to the college.",
            role: "college",
            type: "basic",
        },
        {
            key: "delete_users",
            name: "Delete Users",
            description: "Remove staff or student accounts from the college.",
            role: "college",
            type: "basic",
        },
        {
            key: "change_user_permissions",
            name: "Change User Permissions",
            description: "Grant or revoke permissions for users in the college.",
            role: "college",
            type: "basic",
        },
        {
            key: "manage_branches",
            name: "Manage Branches",
            description: "Create, edit, or remove department / branch records.",
            role: "college",
            type: "basic",
        },
        {
            key: "view_team_analytics",
            name: "View Team Analytics",
            description: "See aggregated placement analytics across the college.",
            role: "college",
            type: "addon",
        },
        {
            key: "verify_student_registrations",
            name: "Verify Student Registrations",
            description: "Approve or reject pending student registration requests.",
            role: "college",
            type: "basic",
        },
        {
            key: "view_bookmarks",
            name: "View Bookmarks",
            description: "Read bookmarked jobs.",
            role: "all",
            type: "basic",
        },
        {
            key: "view_keywords",
            name: "View Keywords",
            description: "View configured job-search keywords.",
            role: "all",
            type: "basic",
        },
        {
            key: "view_viewed_jobs",
            name: "View Viewed Jobs",
            description: "View job click history.",
            role: "all",
            type: "basic",
        },
    ].map((p) => ({ ...p, createdAt: now, updatedAt: now }));

    const res = db.getCollection(COLLECTION).insertMany(docs, { ordered: true });
    print(
        `[seed-permissions] inserted ${
            Object.keys(res.insertedIds || {}).length
        } baseline permissions.`,
    );
})();
