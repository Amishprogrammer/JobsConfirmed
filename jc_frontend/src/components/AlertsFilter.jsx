import React, { useState, useEffect } from "react";
import { Button, Modal, Form, Badge } from "react-bootstrap";
import { FaFilter } from "react-icons/fa";

export default function AlertsFilter({
  BACKEND_API_URL,
  setAlertsFilters,
  alertsFilters,
}) {
  const [showFilter, setShowFilter] = useState(false);
  const [professionalLevels, setProfessionalLevels] = useState([]);
  useEffect(() => {
    fetch(`${BACKEND_API_URL}/api/professional-levels`)
      .then((res) => res.json())
      .then((data) => setProfessionalLevels(data))
      .catch((err) =>
        console.error("Error fetching professional levels:", err)
      );
  }, [BACKEND_API_URL]);

  const handleOpen = () => setShowFilter(true);
  const handleClose = () => setShowFilter(false);

  const handleApply = () => {
    setAlertsFilters(alertsFilters);
    handleClose();
  };

  const handleCloseFilters = () => {
    setAlertsFilters({
      platform: "",
      experience: "",
      duration: "",
    });
  };


  return (
    <>
      {/* Filter Button */}
      <Button
        className="d-flex align-items-center"
        onClick={handleOpen}
        style={{ backgroundColor: '#282E3F', border: 'none' }}
      >
        <FaFilter className="me-2" /> Filter
        {Object.values(alertsFilters).filter((val) => val && val !== "").length > 0 && (
          <Badge bg="light" text="dark" className="ms-2 p-1">
            {Object.values(alertsFilters).filter((val) => val && val !== "").length}
          </Badge>
        )}
      </Button>

      {/* Filter Modal */}
      <Modal
        show={showFilter}
        onHide={handleClose}
        backdrop="static"
        keyboard={false}
        centered
      >
        <Modal.Header closeButton>
          <Modal.Title>Alerts Filter</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form>
            <Form.Group className="mb-3">
              <Form.Label>Platform</Form.Label>
              <Form.Select
                value={alertsFilters.platform || ""}
                onChange={(e) =>
                  setAlertsFilters((prev) => ({ ...prev, platform: e.target.value }))
                }
              >
                <option value="">Select Platform</option>
                <option value="LinkedIn">LinkedIn</option>
                <option value="Instahyre">Instahyre</option>
                <option value="Indeed">Indeed</option>
              </Form.Select>
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Experience Level</Form.Label>
              <Form.Select
                value={alertsFilters.experience || ""}
                onChange={(e) =>
                  setAlertsFilters((prev) => ({
                    ...prev,
                    experience: e.target.value,
                  }))
                }
              >
                <option value="">Select Experience</option>
                {professionalLevels.map((level) => (
                  <option key={level._id} value={level._id}>
                    {level.label}
                  </option>
                ))}
              </Form.Select>
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Duration</Form.Label>
              <Form.Select
                value={alertsFilters.duration || ""}
                onChange={(e) =>
                  setAlertsFilters((prev) => ({ ...prev, duration: e.target.value }))
                }
              >
                <option value="">Select Duration</option>
                <option value="30min">Last 30 minutes</option>
                <option value="1hr">Last 1 hour</option>
                <option value="6hr">Last 6 hours</option>
                <option value="12hr">Last 12 hours</option>
                <option value="24hr">Last 24 hours</option>
              </Form.Select>
            </Form.Group>
          </Form>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={handleClose}>
            Cancel
          </Button>
          <Button variant="danger" onClick={handleCloseFilters}>
            Clear Filters
          </Button>
          <Button onClick={handleApply} style={{ backgroundColor: '#282E3F', border: 'none' }}>
            Apply Filters
          </Button>
        </Modal.Footer>
      </Modal>
    </>
  );
}
