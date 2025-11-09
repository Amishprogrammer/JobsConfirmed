import { lazy } from "react";
import { Button } from "react-bootstrap";
import { FaArrowLeft } from "react-icons/fa";

export default function ManageTeam({
  onBack,
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
}) {
  return (
    <div>
      <Button onClick={onBack} className="mb-3" style={{ backgroundColor: '#282E3F', border: 'none' }}>
        <FaArrowLeft className="me-2" /> Back
      </Button>

    <h2>Manage Team Component</h2>
    </div>
  );
}
