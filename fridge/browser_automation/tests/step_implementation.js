
"use strict";

const {
    openBrowser,
    closeBrowser,
    goto,
    evaluate,
    waitFor
} = require("taiko");

const assert = require("assert");
const http = require("http");

const headless =
    (process.env.headless_chrome || "false").toLowerCase() === "true";

// Node-compatible HTTP GET helper
function getJson(path) {
    return new Promise((resolve, reject) => {
        const request = http.get(
            "http://127.0.0.1:8001" + path,
            (response) => {
                let data = "";

                response.on("data", chunk => {
                    data += chunk;
                });

                response.on("end", () => {
                    try {
                        resolve({
                            status: response.statusCode,
                            body: JSON.parse(data)
                        });
                    } catch (error) {
                        reject(error);
                    }
                });
            }
        );

        request.on("error", reject);
        request.setTimeout(10000, () => {
            request.destroy(new Error("API request timed out"));
        });
    });
}

beforeSuite(async () => {
    await openBrowser({
        headless: headless
    });
});

afterSuite(async () => {
    await closeBrowser();
});

// Open actual Swagger documentation
step("Open Grocery Shopping Agent API documentation", async () => {
    await goto("http://127.0.0.1:8001/docs");
    await waitFor(2000);
});

// Verify Swagger UI
step("Verify Grocery Shopping Agent documentation", async () => {
    const page = await evaluate(() => ({
        title: document.title,
        swaggerLoaded: !!document.querySelector("#swagger-ui")
    }));

    console.log("Swagger page:", page);

    assert.ok(
        page.swaggerLoaded,
        "Swagger UI did not load"
    );
});

// Verify actual backend health
step("Verify the backend health endpoint", async () => {
    const result = await getJson("/api/health");

    console.log("Health response:", result);

    assert.strictEqual(result.status, 200);
    assert.ok(result.body !== null);
});


// Retrieve actual HOME001 weekly grocery list
step("Verify the weekly grocery list for HOME001", async () => {
    const result = await getJson(
        "/api/grocery/weekly-list/HOME001"
    );

    console.log(
        "Weekly grocery list:",
        JSON.stringify(result.body, null, 2)
    );

    assert.strictEqual(result.status, 200);
    assert.ok(result.body !== null);

    const items = result.body.items;

    // Check that each item and unit combination is unique
    const uniqueItems = new Set(
        items.map(item =>
            `${item.item_name.trim().toLowerCase()}-${item.unit.trim().toLowerCase()}`
        )
    );

    assert.strictEqual(
        items.length,
        uniqueItems.size,
        "Duplicate grocery items detected!"
    );

    console.log("Duplicate check passed.");
});
