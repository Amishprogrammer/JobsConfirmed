const getExperienceLabel = (exp) => {
  switch (exp) {
    case "68e22359cc614b3ecba91c45":
      return "No Experience";
    case "68e22359cc614b3ecba91c46":
      return "Exp 1-2 yrs";
    case "68e22359cc614b3ecba91c47":
      return "Exp 3-6 yrs";
    case "68e22359cc614b3ecba91c48":
      return "Exp 7-12 yrs";
    case "68e22359cc614b3ecba91c49":
      return "Exp 13-20 yrs";
    case "68e22359cc614b3ecba91c4a":
      return "Exp 21-30 yrs";
    case "68e22359cc614b3ecba91c4b":
      return "Exp 31+ yrs";
  }
};

export { getExperienceLabel };
