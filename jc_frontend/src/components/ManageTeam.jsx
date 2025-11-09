import { useEffect, useState } from "react";
import { Button, Spinner, Card, Row, Col, Modal } from "react-bootstrap";
import {
  FaArrowLeft,
  FaEnvelope,
  FaTrash,
  FaUserLock,
  FaUserCheck,
  FaUserShield,
} from "react-icons/fa";

export default function ManageTeam({
  onBack,
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
}) {
  const [users, setUsers] = useState([]);
  const [refetchFlag, setRefetchFlag] = useState(false);
  const [loading, setLoading] = useState(true);
  const [showToggleBlockConfirm, setShowToggleBlockConfirm] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [inviteSending, setInviteSending] = useState(false);

  useEffect(() => {
    const fetchUsers = async () => {
      try {
        const res = await fetch(
          `${BACKEND_API_URL}/api/users/${college_id}/users-with-role?role=college`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
              Key: JSON.stringify({ email, role }),
            },
          }
        );
        const data = await res.json();
        setUsers(data.users || []);
      } catch (err) {
        console.error("Error fetching users:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchUsers();
  }, [BACKEND_API_URL, token, email, role, college_id, refetchFlag]);

  const handleBlockUnblock = async () => {
    try {
      const res = await fetch(
        `${BACKEND_API_URL}/api/users/${college_id}/${selectedUser._id}/toggle-block`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email, role }),
          },
        }
      );
      setRefetchFlag(!refetchFlag);
    } catch (err) {
      console.error("Error toggling block status:", err);
      alert("Failed to toggle block status");
    }
  };

  const toggleBlockUser = async () => {
    setShowToggleBlockConfirm(false);
    handleBlockUnblock();
  };

  const handleSendInvite = async () => {
    setInviteSending(true);
    alert(`Sending invite email to user ${selectedUser.name}`);
    setTimeout(() => {
      setInviteSending(false);
    }, 2000); // Simulate delay
  };

  const handleDelete = async (user) => {
    if (window.confirm("Are you sure you want to delete this user?")) {
      // Backend API: /api/users/:id/delete
      alert(`Deleting user ${user.name}`);
    }
  };

  const handleChangePermissions = async (user) => {
    // Open modal or navigate to permissions page
    alert(`Change permissions for user ${user.name}`);
  };

  if (loading) {
    return (
      <div className="text-center mt-5">
        <Spinner animation="border" />
      </div>
    );
  }

  return (
    <div>
      <Button
        onClick={onBack}
        className="mb-3"
        style={{ backgroundColor: "#282E3F", border: "none" }}
      >
        <FaArrowLeft className="me-2" /> Back
      </Button>

      <div
        className="w-100 border rounded shadow-sm p-2 text-white mb-4"
        style={{ backgroundColor: "#282E3F" }}
      >
        <h4 className="mb-0 text-center">Manage Team</h4>
      </div>

      <Row>
        {users.length === 0 && (
          <p className="text-center text-muted">No users found.</p>
        )}
        {users.map((user) => (
          <Col key={user._id} className="mb-4">
            <Card
              className="shadow-sm border-0 h-100"
              style={{ backgroundColor: "#EBECF2" }}
            >
              <Card.Body className="d-flex flex-column justify-content-between">
                <div>
                  <h5 className="mb-1">{user.name}</h5>
                  <p className="mb-1 text-muted">{user.email}</p>
                  <p className="mb-1">
                    <strong>Status:</strong>{" "}
                    {user.isBlocked ? (
                      <span className="text-danger">Blocked</span>
                    ) : (
                      <span className="text-success">Active</span>
                    )}
                  </p>
                  <p className="mb-0">
                    <strong>Joined:</strong>{" "}
                    {new Date(user.createdAt).toLocaleDateString("en-GB")}
                  </p>
                </div>

                <div className="d-flex justify-content-end flex-wrap mt-3">
                  <Button
                    variant={user.isBlocked ? "success" : "danger"}
                    className="me-2 mb-2"
                    onClick={() => {
                      setSelectedUser(user);
                      setShowToggleBlockConfirm(true);
                    }}
                  >
                    {user.isBlocked ? (
                      <>
                        <FaUserCheck className="me-1" /> Unblock
                      </>
                    ) : (
                      <>
                        <FaUserLock className="me-1" /> Block
                      </>
                    )}
                  </Button>
                  <Modal
                    show={showToggleBlockConfirm}
                    onHide={() => setShowToggleBlockConfirm(false)}
                    centered
                    backdrop="static"
                  >
                    <Modal.Body>
                      <div className="mb-3">
                        Are you sure you want to{" "}
                        {selectedUser?.isBlocked ? "unblock" : "block"}{" "}
                        {selectedUser?.name}?
                      </div>
                      <div className="d-flex justify-content-end gap-2">
                        <Button
                          onClick={toggleBlockUser}
                          style={{ backgroundColor: "#282E3F", border: "none" }}
                        >
                          Yes
                        </Button>
                        <Button
                          variant="secondary"
                          onClick={() => setShowToggleBlockConfirm(false)}
                        >
                          No
                        </Button>
                      </div>
                    </Modal.Body>
                  </Modal>

                  <Button
                    variant="info"
                    className="me-2 mb-2"
                    onClick={() => {
                      setSelectedUser(user);
                      handleSendInvite()}
                    }
                    disabled={inviteSending}
                  >
                    <FaEnvelope className="me-1" /> {inviteSending ? "Sending..." : "Re-Send Invite"}
                  </Button>

                  <Button
                    variant="secondary"
                    className="me-2 mb-2"
                    onClick={() => handleChangePermissions(user)}
                  >
                    <FaUserShield className="me-1" /> Permissions
                  </Button>

                  <Button
                    variant="danger"
                    className="mb-2"
                    onClick={() => handleDelete(user)}
                  >
                    <FaTrash className="me-1" /> Delete
                  </Button>
                </div>
              </Card.Body>
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  );
}
