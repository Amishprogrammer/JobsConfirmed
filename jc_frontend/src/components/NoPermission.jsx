import { FaLock } from "react-icons/fa";

function NoPermission({ action, params }) {
  return (
    <div
      className="d-flex flex-column justify-content-center align-items-center text-center mt-4 p-4"
      style={{
        minHeight: "70vh",
        backgroundColor: "#f8f9fa",
        borderRadius: "12px",
        padding: "40px",
        boxShadow: "0 2px 6px rgba(0, 0, 0, 0.1)",
      }}
    >
      <div
        className="d-flex justify-content-center align-items-center mb-4"
        style={{
          width: "90px",
          height: "90px",
          borderRadius: "50%",
          backgroundColor: "#e9ecef",
        }}
      >
        <FaLock size={40} color="#dc3545" />
      </div>

      <h3 className="text-danger fw-bold mb-2">Access Restricted</h3>
      <p className="text-muted mb-4" style={{ maxWidth: "400px" }}>
        You currently don’t have permission to view this page or perform this
        action. Please contact your administrator to request access.
      </p>

      <button
        className="btn btn-outline-danger"
        onClick={() => {
          if (typeof action === "function") {
            action(params || "/");
          }
        }}
      >
        Go Back
      </button>
    </div>
  );
}

export default NoPermission;
