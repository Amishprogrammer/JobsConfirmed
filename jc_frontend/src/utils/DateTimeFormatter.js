  const formatDateTime = (dateString) => {
    const dateObj = new Date(dateString);
    const day = dateObj.getDate();

    const getOrdinalSuffix = (d) => {
      if (d > 3 && d < 21) return "th";
      switch (d % 10) {
        case 1:
          return "st";
        case 2:
          return "nd";
        case 3:
          return "rd";
        default:
          return "th";
      }
    };

    const daySuffix = getOrdinalSuffix(day);

    const formattedDate = dateObj.toLocaleDateString("en-US", {
      month: "long",
      day: "numeric",
      year: "numeric",
    });

    const formattedTime = dateObj.toLocaleTimeString("en-US", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: true,
    });

    return (
      formattedDate
        .replace(`${day}`, `${day}${daySuffix}`)
        .replace(new RegExp(`\\b${day}${daySuffix}`), `${day}${daySuffix}`) +
      ` at ${formattedTime}`
    );
  };

export { formatDateTime };