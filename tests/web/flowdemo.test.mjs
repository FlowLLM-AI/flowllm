import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";

const script = readFileSync(new URL("../../examples/flowdemo/static/assets/demo.js", import.meta.url), "utf8");

for (const outcome of ["success", "failure"]) {
  test(`a late ${outcome} cannot replace the latest greeting`, async () => {
    const requests = [];
    let submit;
    const elements = {
      h1: {},
      form: { addEventListener: (_, handler) => { submit = handler; } },
      input: { value: "Alice" },
      select: { value: "en" },
    };
    runInNewContext(script, {
      document: { querySelector: selector => elements[selector] },
      fetch: () => new Promise((resolve, reject) => requests.push({ resolve, reject })),
    });

    const event = { preventDefault() {} };
    const first = submit(event);
    elements.input.value = "Bob";
    const latest = submit(event);
    requests[1].resolve({ json: async () => ({ success: true, answer: "Hello, Bob!" }) });
    await latest;
    assert.equal(elements.h1.textContent, "Hello, Bob!");

    if (outcome === "success") {
      requests[0].resolve({ json: async () => ({ success: true, answer: "Hello, Alice!" }) });
    } else {
      requests[0].reject(new Error("Offline"));
    }
    await first;
    assert.equal(elements.h1.textContent, "Hello, Bob!");
  });
}
