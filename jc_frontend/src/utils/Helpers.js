import { apiFetch } from "./APIFetcher";
const BACKEND_API_URL = import.meta.env.VITE_BACKEND_URI;

const fetchProfessionalLevels = async () => {
  try {
    const res = await apiFetch(`${BACKEND_API_URL}/api/professional-levels`);
    const data = await res.json();
    return data;
  } catch (err) {
    console.error("Error fetching professional levels:", err);
  }
};

const professionalLevels = await fetchProfessionalLevels();
const experienceMap = new Map();
professionalLevels.forEach((level) => {
  experienceMap.set(level.value, level.label);
});

const experienceMapById = new Map();
professionalLevels.forEach((level) => {
  experienceMapById.set(level._id.toString(), level.label);
});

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
