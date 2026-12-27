const title = document.querySelector("h1");
document.querySelector("form").addEventListener("submit", async event => {
  event.preventDefault();
  const name = document.querySelector("input").value;
  const language = document.querySelector("select").value;
  try {
    const response = await fetch("/jobs/greet", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({name, language})
    });
    const result = await response.json();
    title.textContent = result.success ? result.answer : result.metadata.error.code;
  } catch {
    title.textContent = "Service unavailable";
  }
});
