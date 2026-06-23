import { apiFetch } from "./APIFetcher";
const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

// Module-level caches. Populated lazily by loadProfessionalLevels(); until the
// fetch succeeds these stay empty and the lookups fall back to a sensible label.
const experienceMap = new Map();
const experienceMapById = new Map();

const fetchProfessionalLevels = async () => {
  try {
    const res = await apiFetch(`${BACKEND_API_URL}/api/professional-levels`);
    const data = await res.json();
    // Always return an array so the caller can safely forEach over it.
    return Array.isArray(data) ? data : [];
  } catch (err) {
    console.error("Error fetching professional levels:", err);
    // Never throw at import time; resolve to an empty list on failure.
    return [];
  }
};

// Fire-and-forget loader: populates the caches on first successful fetch and
// swallows any error. Kept out of top-level await so importing this module
// never blocks on (or crashes from) a network call.
const loadProfessionalLevels = async () => {
  const professionalLevels = await fetchProfessionalLevels();
  if (!Array.isArray(professionalLevels)) {
    return;
  }
  professionalLevels.forEach((level) => {
    if (!level) return;
    if (level.value !== null && level.value !== undefined) {
      experienceMap.set(level.value.toString(), level.label);
    }
    if (level._id !== null && level._id !== undefined) {
      experienceMapById.set(level._id.toString(), level.label);
    }
  });
};

// Trigger the load once on module import (no top-level await).
loadProfessionalLevels();

const getExperienceLabel = (exp) => {
  if (exp === null || exp === undefined) {
    return "Experience Not Specified";
  }
  return experienceMap.get(exp.toString()) || "Experience Not Specified";
};

const getExperienceLabelById = (id) => {
  if (id === null || id === undefined) {
    return "Experience Not Specified";
  }
  return experienceMapById.get(id.toString()) || "Experience Not Specified";
};


export { getExperienceLabel, getExperienceLabelById };
