/* Custom cell renderers for dash-ag-grid (auto-loaded by Dash from ./assets).
   EmailLink: shows an e-mail cell as a mailto link (Guest lecturers page).
   ExternalLink: shows a URL cell as a short link opening in a new tab. The cell value stays the raw URL,
   so sorting, filtering and the CSV export use the full address. */
var dagcomponentfuncs = (window.dashAgGridComponentFunctions = window.dashAgGridComponentFunctions || {});

dagcomponentfuncs.ExternalLink = function (props) {
  if (!props.value) {
    return null;
  }
  return React.createElement(
    "a",
    { href: props.value, target: "_blank", rel: "noopener noreferrer", title: props.value },
    "Open ↗"
  );
};

dagcomponentfuncs.EmailLink = function (props) {
  if (!props.value) {
    return null;
  }
  return React.createElement("a", { href: "mailto:" + props.value, title: "Write to " + props.value }, props.value);
};
