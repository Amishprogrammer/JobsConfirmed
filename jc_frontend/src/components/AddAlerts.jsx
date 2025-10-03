import React from "react";
import { useState } from "react";
import { Modal, Button, Form, Alert } from "react-bootstrap";
import {FaTimes } from "react-icons/fa";

export default function AddAlerts(props) {
  const [showModal, setShowModal] = useState(false);
  const [keyword, setKeyword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const keywordRegex = /^[A-Za-z\s#+.-]+$/;

  const handleAddKeyword = async () => {
    setMessage("");
    setError("");

    if (!keywordRegex.test(keyword)) {
      setError("Keyword can only contain alphabets, spaces, # and +.");
      return;
    }

    try {
      // Call API to add keyword
      const response = await fetch(`${props.BACKEND_API_URL}/api/keywords/add`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${props.token}`,
          Key: JSON.stringify({ email: props.email, role: props.role })
        },
        body: JSON.stringify({ keyword, collegeId: props.college_id }),
      });

      const data = await response.json();

      if (response.ok) {
        setMessage("Keyword added successfully!");
        setKeyword("");
        // Optionally close modal after delay
        setTimeout(() => {
          setShowModal(false);
          setError("");
          setMessage("");
          setKeyword("");
          props.setReloadKeywords((prev) => prev + 1);
        }, 1500);
      } else {
        setError(data.message || "Failed to add keyword.");
      }
    } catch (err) {
      setError("Something went wrong. Please try again.");
    }
  };

  return (
    <div>
      {props.role === "college" && (
        <Button variant="dark" onClick={() => setShowModal(true)}>
          + New Alert
        </Button>
      )}
      {showModal && (
        <Modal
          show={showModal}
          onHide={() => {
            setShowModal(false);
            setError("");
            setMessage("");
            setKeyword("");
          }}
          backdrop="static"
          keyboard={false}
          centered
        >
          <Modal.Header>
            <Modal.Title>Add a new alert</Modal.Title>
            <FaTimes
              className="ms-auto"
              style={{ cursor: "pointer" }}
              onClick={() => {
                setShowModal(false);
                setError("");
                setMessage("");
                setKeyword("");
              }}
            />
          </Modal.Header>
          <Modal.Body>
            {error && <Alert variant="danger">{error}</Alert>}
            {message && <Alert variant="success">{message}</Alert>}

            <Form.Group>
              <Form.Label>Keyword</Form.Label>
              <Form.Control
                type="text"
                value={keyword}
                placeholder="Enter keyword"
                minLength={3}
                maxLength={40}
                onChange={(e) => setKeyword(e.target.value)}
              />
            </Form.Group>
          </Modal.Body>
          <Modal.Footer>
            <Button
              variant="secondary"
              onClick={() => {
                setShowModal(false);
                setError("");
                setMessage("");
                setKeyword("");
              }}
            >
              Close
            </Button>
            <Button variant="dark" onClick={handleAddKeyword}>
              Add
            </Button>
          </Modal.Footer>
        </Modal>
      )}
    </div>
  );
}
