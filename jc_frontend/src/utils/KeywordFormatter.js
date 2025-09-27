const formatKeyword = (keyword) => {
  return keyword
    .toLowerCase()
    .split(" ")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
};

export { formatKeyword };
