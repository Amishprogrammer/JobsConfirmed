const getExperienceLabel = (exp) => {
  switch (exp) {
    case 0:
      return "Intern";
    case 1:
      return "Entry Level";
    case 2:
      return "Associate Level";
    case 3:
      return "Mid Level";
    case 4:
      return "Senior Level";
    case 5:
      return "Director Level";
    case 6:
      return "Executive Level";
  }
};

export { getExperienceLabel };
