// Small DOM helpers shared by all views.

/** h("div.card#id", { onclick, title }, child1, "text", ...) */
export function h(tag, attributes, ...children) {
  const [tagName, ...selectorParts] = tag.split(/(?=[.#])/);
  const element = document.createElement(tagName || "div");
  for (const selectorPart of selectorParts) {
    if (selectorPart[0] === ".") element.classList.add(selectorPart.slice(1));
    else if (selectorPart[0] === "#") element.id = selectorPart.slice(1);
  }
  if (attributes && (typeof attributes !== "object" || attributes instanceof Node || Array.isArray(attributes))) {
    children.unshift(attributes);
    attributes = null;
  }
  for (const [attributeName, attributeValue] of Object.entries(attributes || {})) {
    if (attributeValue == null || attributeValue === false) continue;
    if (attributeName.startsWith("on") && typeof attributeValue === "function") element.addEventListener(attributeName.slice(2), attributeValue);
    else if (attributeName === "dataset") Object.assign(element.dataset, attributeValue);
    else if (attributeName === "text") element.textContent = attributeValue;
    else element.setAttribute(attributeName, attributeValue === true ? "" : attributeValue);
  }
  for (const child of children.flat()) {
    if (child == null || child === false) continue;
    element.appendChild(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return element;
}

export const store = {
  get(key, fallback = null) {
    try {
      const storedValue = localStorage.getItem("mplab." + key);
      return storedValue === null ? fallback : storedValue;
    } catch {
      return fallback;
    }
  },
  set(key, value) {
    try {
      localStorage.setItem("mplab." + key, value);
    } catch {
      /* storage unavailable (private mode) - ignore */
    }
  },
  remove(key) {
    try {
      localStorage.removeItem("mplab." + key);
    } catch {
      /* ignore */
    }
  },
};
