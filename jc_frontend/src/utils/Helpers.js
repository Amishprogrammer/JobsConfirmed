  const getExperienceLabel = (exp) => {
    switch (exp) {
      case 1:
        return "Intern";
      case 2:
        return "Entry Level";
      case 3:
        return "Mid Level";
      case 4:
        return "Senior Level";
    }
  };

  export { getExperienceLabel };