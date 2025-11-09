import { useEffect, useState } from "react";
import {
  Button,
  Spinner,
  Card,
  Row,
  Col,
  Modal,
  Form,
  Alert,
} from "react-bootstrap";
import {
  FaArrowLeft,
  FaEnvelope,
  FaTrash,
  FaUserLock,
  FaUserCheck,
  FaUserShield,
  FaPlus,
  FaTimes,
} from "react-icons/fa";

export default function ManageTeam({
  onBack,
  BACKEND_API_URL,
  token,
  email,
  role,
  college_id,
  user_permissions,
}) {
  const [users, setUsers] = useState([]);
  const [refetchFlag, setRefetchFlag] = useState(false);
  const [loading, setLoading] = useState(true);
  const [showToggleBlockConfirm, setShowToggleBlockConfirm] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [inviteSending, setInviteSending] = useState(false);
  const [showAddUserConfirm, setShowAddUserConfirm] = useState(false);
  const [addError, setAddError] = useState("");
  const [addMessage, setAddMessage] = useState("");
  const [newUserDetails, setNewUserDetails] = useState({ name: "", email: "" });
  const [addingUser, setAddingUser] = useState(false);
  const [showDeleteUserConfirm, setShowDeleteUserConfirm] = useState(false);
  const [deletingUser, setDeletingUser] = useState(false);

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

  const handleAddUser = async () => {
    setAddingUser(true);
    try {
      const res = await fetch(
        `${BACKEND_API_URL}/api/users/${college_id}/register`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email, role }),
          },
          body: JSON.stringify(newUserDetails),
        }
      );
      const data = await res.json();
      if (res.ok) {
        setAddMessage("User added successfully!");
        setAddError("");
        setRefetchFlag(!refetchFlag);
        setTimeout(() => {
          setShowAddUserConfirm(false);
          setAddMessage("");
        }, 1500);
      } else {
        setAddError(data.message || "Error adding user");
        setAddMessage("");
      }
    } catch (err) {
      console.error("Error adding user:", err);
      setAddError("Error adding user");
      setAddMessage("");
    } finally {
      setNewUserDetails({ name: "", email: "" });
      setAddingUser(false);
    }
  };

  const handleSendInvite = async () => {
    setInviteSending(true);
    try {
      const res = await fetch(
        `${BACKEND_API_URL}/api/users/invite-resend/${selectedUser._id}`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email, role }),
          },
        }
      );
    } catch (err) {
      console.error("Error resending invite:", err);
      alert("Failed to resend invite");
    } finally {
      setInviteSending(false);
      setSelectedUser(null);
    }
  };

  const handleDelete = async () => {
    setDeletingUser(true);
    try {
      const res = await fetch(
        `${BACKEND_API_URL}/api/users/${college_id}/${selectedUser._id}/delete`,
        {
          method: "DELETE",
          headers: {
            Authorization: `Bearer ${token}`,
            Key: JSON.stringify({ email, role }),
          },
        }
      );
    } catch (err) {
      console.error("Error deleting user:", err);
      alert("Failed to delete user");
    } finally {
      setShowDeleteUserConfirm(false);
      setDeletingUser(false);
      setRefetchFlag(!refetchFlag);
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
      <div className="d-flex justify-content-between align-items-center mb-3">
        <Button
          onClick={onBack}
          style={{ backgroundColor: "#282E3F", border: "none" }}
        >
          <FaArrowLeft className="me-2" /> Back
        </Button>

        {user_permissions.includes("add_users") && (
          <Button
            onClick={() => setShowAddUserConfirm(true)}
            style={{ backgroundColor: "#282E3F", border: "none" }}
          >
            <FaPlus className="me-2" /> Add User
          </Button>
        )}

        <Modal
          show={showAddUserConfirm}
          onHide={() => {
            setShowAddUserConfirm(false);
            setAddError("");
            setAddMessage("");
          }}
          centered
          backdrop="static"
        >
          <Modal.Header>
            <Modal.Title>New User</Modal.Title>
            <FaTimes
              className="ms-auto"
              style={{ cursor: "pointer" }}
              onClick={() => {
                setShowAddUserConfirm(false);
                setAddError("");
                setAddMessage("");
              }}
            />
          </Modal.Header>

          {/* ✅ Entire form inside Modal.Body */}
          <Form
            onSubmit={(e) => {
              e.preventDefault();
              handleAddUser();
            }}
          >
            <Modal.Body>
              {addError && <Alert variant="danger">{addError}</Alert>}
              {addMessage && <Alert variant="success">{addMessage}</Alert>}

              <Form.Group className="mb-3">
                <Form.Label className="mt-1">Name</Form.Label>
                <Form.Control
                  type="text"
                  value={newUserDetails.name}
                  placeholder="Enter name"
                  minLength={3}
                  maxLength={100}
                  required
                  onChange={(e) =>
                    setNewUserDetails({
                      ...newUserDetails,
                      name: e.target.value,
                    })
                  }
                />
              </Form.Group>

              <Form.Group className="mb-3">
                <Form.Label className="mt-1">Email</Form.Label>
                <Form.Control
                  type="email"
                  value={newUserDetails.email}
                  placeholder="Enter Email"
                  required
                  onChange={(e) =>
                    setNewUserDetails({
                      ...newUserDetails,
                      email: e.target.value,
                    })
                  }
                />
              </Form.Group>
            </Modal.Body>

            <Modal.Footer>
              <Button
                variant="secondary"
                onClick={() => {
                  setShowAddUserConfirm(false);
                  setAddError("");
                  setAddMessage("");
                }}
              >
                Close
              </Button>
              {/* ✅ This is now part of the form */}
              <Button
                variant="dark"
                type="submit"
                style={{ backgroundColor: "#282E3F", border: "none" }}
                disabled={addingUser}
              >
                {addingUser ? "Adding..." : "Add User"}
              </Button>
            </Modal.Footer>
          </Form>
        </Modal>
      </div>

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
          <Col key={user._id} lg={12} className="mb-4">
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

                  {!user.isVerified ? (
                    <Button
                      variant="info"
                      className="me-2 mb-2"
                      onClick={() => {
                        setSelectedUser(user);
                        handleSendInvite();
                      }}
                      disabled={inviteSending}
                    >
                      <FaEnvelope className="me-1" />{" "}
                      {inviteSending ? "Sending..." : "Re-Send Invite"}
                    </Button>
                  ) : null}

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
                    onClick={() => {
                      setSelectedUser(user);
                      setShowDeleteUserConfirm(true);
                    }}
                  >
                    <FaTrash className="me-1" /> Delete
                  </Button>
                  <Modal
                    show={showDeleteUserConfirm}
                    onHide={() => setShowDeleteUserConfirm(false)}
                    centered
                    backdrop="static"
                  >
                    <Modal.Body>
                      <div className="mb-3">
                        Are you sure you want to delete user{" "}
                        {selectedUser?.name}?
                      </div>
                      <div className="d-flex justify-content-end gap-2">
                        <Button
                          onClick={handleDelete}
                          style={{ backgroundColor: "#282E3F", border: "none" }}
                        >
                          Yes
                        </Button>
                        <Button
                          variant="secondary"
                          onClick={() => setShowDeleteUserConfirm(false)}
                        >
                          No
                        </Button>
                      </div>
                    </Modal.Body>
                  </Modal>
                </div>
              </Card.Body>
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  );
}
