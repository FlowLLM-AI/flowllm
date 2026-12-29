const title = document.querySelector("h1");
let latestRequest = 0;

document.querySelector("form").addEventListener("submit", async event => {
  event.preventDefault();
  const request = ++latestRequest;
  const name = document.querySelector("input").value;
  const language = document.querySelector("select").value;
  let message;
  try {
    const response = await fetch("/jobs/greet", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({name, language})
    });
    const result = await response.json();
    message = result.success ? result.answer : result.metadata.error.code;
  } catch {
    message = "Service unavailable";
  }
  if (request === latestRequest) title.textContent = message;
});
