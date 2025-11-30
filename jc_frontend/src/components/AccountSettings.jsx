export default function AccountSettings({
  token,
  BACKEND_API_URL,
  email,
  role,
  user_permissions,
  no_permission_callback,
}) {
  return (
    <>
    <div
      className="w-100 border rounded shadow-sm p-2 text-white"
      style={{ backgroundColor: "#282E3F" }}
    >
      <h4 className="mb-0" style={{ textAlign: "center" }}>
        Account Settings
      </h4>
    </div>
    <div style={{ textAlign: "center" }} className="mt-3">Feature to be rolled out soon</div>
    </>
  );
}
