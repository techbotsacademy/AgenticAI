const API_BASE = "http://127.0.0.1:8001/api";
const HOUSEHOLD_ID = "HOME001";

let currentCartId = null;
let latestComparison = null;

document.getElementById("householdDisplay").textContent = HOUSEHOLD_ID;

// API HELPER
async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API_BASE}${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const text = await response.text();
    let data = {};

    try {
        data = text ? JSON.parse(text) : {};
    } catch {
        data = { detail: text };
    }

    if (!response.ok) {
        throw new Error(data.detail || `Request failed: ${response.status}`);
    }

    return data;
}

// HELPERS
function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

function showToast(message) {
    const toast = document.getElementById("toast");
    toast.textContent = message;
    toast.style.display = "block";

    setTimeout(() => {
        toast.style.display = "none";
    }, 3000);
}

function getItems(data) {
    if (Array.isArray(data)) return data;
    if (Array.isArray(data.items)) return data.items;
    if (Array.isArray(data.shopping_list)) return data.shopping_list;
    if (Array.isArray(data.inventory)) return data.inventory;
    if (Array.isArray(data.shopping_items)) return data.shopping_items;
    return [];
}

function formatQuantity(quantity, unit) {
    return `${quantity ?? 0} ${unit ?? ""}`.trim();
}

// NAVIGATION
function navigateTo(pageName) {
    document.querySelectorAll(".page").forEach(page => {
        page.classList.remove("active");
    });

    document.querySelectorAll(".nav-btn").forEach(button => {
        button.classList.toggle(
            "active",
            button.dataset.page === pageName
        );
    });

    const page = document.getElementById(pageName);
    if (page) page.classList.add("active");

    if (pageName === "dashboard") loadDashboard();
    if (pageName === "ideal") {
        loadIdealInventory();
        loadIdealComparison();
    }
    if (pageName === "shopping") loadShoppingList();
    if (pageName === "comparison") loadComparison();
    if (pageName === "cart") loadCurrentCart();
    if (pageName === "orders") loadOrders();
}

document.querySelectorAll(".nav-btn").forEach(button => {
    button.addEventListener("click", () => {
        navigateTo(button.dataset.page);
    });
});

// BACKEND CONNECTION
async function checkBackend() {
    const dot = document.getElementById("connectionDot");
    const text = document.getElementById("connectionText");

    try {
        await apiRequest("/health");
        dot.className = "dot online";
        text.textContent = "Backend Connected";
    } catch (error) {
        dot.className = "dot offline";
        text.textContent = "Backend Disconnected";
        console.error(error);
    }
}

// DASHBOARD
async function loadDashboard() {
    try {
        const [inventoryData, shoppingData] = await Promise.all([
            apiRequest(`/grocery/inventory/${HOUSEHOLD_ID}`),
            apiRequest(`/grocery/weekly-list/${HOUSEHOLD_ID}/shopping`)
        ]);

        const inventory = getItems(inventoryData);
        const shopping = getItems(shoppingData);

        document.getElementById("inventoryCount").textContent =
            inventory.length;

        document.getElementById("shoppingCount").textContent =
            shopping.length;

        document.getElementById("dashboardInventory").innerHTML =
            inventory.length
                ? inventory.map(item => `
                    <div class="item-row">
                        <div>
                            <div class="item-name">${escapeHTML(item.item_name)}</div>
                            <div class="item-detail">
                                Quantity: ${escapeHTML(formatQuantity(item.quantity, item.unit))}
                            </div>
                        </div>
                        <span class="status-sufficient">✓ Available</span>
                    </div>
                `).join("")
                : '<p class="empty">No fridge inventory found.</p>';

    } catch (error) {
        console.error("Dashboard error:", error);
        document.getElementById("dashboardInventory").innerHTML =
            '<p class="empty">Unable to load dashboard data. Check backend.</p>';
    }
}

// IDEAL INVENTORY: LOAD
async function loadIdealInventory() {
    const container = document.getElementById("idealInventoryList");
    container.innerHTML = '<p class="empty">Loading ideal inventory...</p>';

    try {
        const data = await apiRequest(
            `/grocery/ideal-inventory/${HOUSEHOLD_ID}`
        );

        const items = getItems(data);

        if (!items.length) {
            container.innerHTML =
                '<p class="empty">No ideal inventory items added yet.</p>';
            return;
        }

        container.innerHTML = items.map(item => `
            <div class="item-row">
                <div>
                    <div class="item-name">${escapeHTML(item.item_name)}</div>
                    <div class="item-detail">
                        Weekly target:
                        ${escapeHTML(formatQuantity(item.target_quantity, item.unit))}
                    </div>
                </div>
                <button class="delete-btn"
                    onclick="deleteIdealItem('${encodeURIComponent(item.item_name)}','${encodeURIComponent(item.unit)}')">
                    Delete
                </button>
            </div>
        `).join("");

    } catch (error) {
        console.error(error);
        container.innerHTML =
            '<p class="empty">Could not load ideal inventory.</p>';
    }
}

// IDEAL INVENTORY: ADD OR UPDATE
async function saveIdealItem() {
    const itemName = document.getElementById("idealItemName").value.trim();
    const quantity = Number(document.getElementById("idealQuantity").value);
    const unit = document.getElementById("idealUnit").value;

    if (!itemName || !Number.isFinite(quantity) || quantity <= 0) {
        showToast("Enter a valid item name and quantity.");
        return;
    }

    try {
        await apiRequest("/grocery/ideal-inventory", {
            method: "POST",
            body: JSON.stringify({
                household_id: HOUSEHOLD_ID,
                item_name: itemName,
                quantity,
                unit
            })
        });

        document.getElementById("idealItemName").value = "";
        document.getElementById("idealQuantity").value = "";

        await loadIdealInventory();
        await loadIdealComparison();

        showToast("Ideal inventory saved successfully.");

    } catch (error) {
        console.error(error);
        showToast(error.message || "Could not save item.");
    }
}

// IDEAL INVENTORY: DELETE
async function deleteIdealItem(encodedName, encodedUnit) {
    const itemName = decodeURIComponent(encodedName);
    const unit = decodeURIComponent(encodedUnit);

    if (!confirm(`Delete ${itemName} from ideal inventory?`)) return;

    try {
        await apiRequest(
            `/grocery/ideal-inventory/${HOUSEHOLD_ID}?item_name=${encodeURIComponent(itemName)}&unit=${encodeURIComponent(unit)}`,
            { method: "DELETE" }
        );

        await loadIdealInventory();
        await loadIdealComparison();

        showToast("Ideal inventory item deleted.");

    } catch (error) {
        console.error(error);
        showToast(error.message || "Could not delete item.");
    }
}

// IDEAL INVENTORY: COMPARE STOCK
async function loadIdealComparison() {
    const container = document.getElementById("idealComparison");
    if (!container) return;

    container.innerHTML = '<p class="empty">Comparing stock...</p>';

    try {
        const data = await apiRequest(
            `/grocery/ideal-inventory/${HOUSEHOLD_ID}/comparison`
        );

        const items = data.comparison || [];

        if (!items.length) {
            container.innerHTML =
                '<p class="empty">No ideal inventory items to compare.</p>';
            return;
        }

        container.innerHTML = items.map(item => {
            const isMissing = item.missing_quantity > 0;
            return `
                <div class="item-row">
                    <div>
                        <div class="item-name">${escapeHTML(item.item_name)}</div>
                        <div class="item-detail">
                            Target: ${escapeHTML(formatQuantity(item.target_quantity, item.unit))} |
                            Available: ${escapeHTML(formatQuantity(item.available_quantity, item.unit))} |
                            Missing: ${escapeHTML(formatQuantity(item.missing_quantity, item.unit))}
                        </div>
                    </div>
                    <span class="${isMissing ? "status-missing" : "status-sufficient"}">
                        ${isMissing ? "⚠ Need to Buy" : "✓ Sufficient"}
                    </span>
                </div>
            `;
        }).join("");

    } catch (error) {
        console.error(error);
        container.innerHTML =
            '<p class="empty">Could not compare stock.</p>';
    }
}

// MISSING ITEMS TO SHOPPING LIST
async function addMissingToShoppingList() {
    try {
        const data = await apiRequest(
            `/grocery/ideal-inventory/${HOUSEHOLD_ID}/generate-shopping-list`,
            { method: "POST" }
        );

        await loadShoppingList();
        await loadDashboard();

        showToast(
            `${data.total_items} missing items added to shopping list!`
        );

        navigateTo("shopping");

    } catch (error) {
        console.error(error);
        showToast(error.message || "Could not generate shopping list.");
    }
}

// SHOPPING LIST
async function loadShoppingList() {
    const container = document.getElementById("shoppingList");
    container.innerHTML = '<p class="empty">Loading shopping list...</p>';

    try {
        const data = await apiRequest(
            `/grocery/weekly-list/${HOUSEHOLD_ID}/shopping`
        );

        const items = data.shopping_list || [];

        if (!items.length) {
            container.innerHTML =
                '<p class="empty">Your shopping list is empty.</p>';
            return;
        }

        container.innerHTML = items.map(item => `
            <div class="item-row">
                <div>
                    <div class="item-name">${escapeHTML(item.name)}</div>
                    <div class="item-detail">
                        To purchase: ${escapeHTML(formatQuantity(
                            item.missing_quantity,
                            item.unit
                        ))}
                    </div>
                    <div class="item-detail">
                        Required: ${escapeHTML(formatQuantity(
                            item.required_quantity,
                            item.unit
                        ))}
                        | Available: ${escapeHTML(formatQuantity(
                            item.available_quantity,
                            item.unit
                        ))}
                    </div>
                </div>
                <span class="status-missing">🛒 To Buy</span>
            </div>
        `).join("");

    } catch (error) {
        console.error(error);
        container.innerHTML =
            '<p class="empty">Could not load shopping list.</p>';
    }
}

// PRICE COMPARISON
async function loadComparison() {
    const container = document.getElementById("comparisonResults");

    container.innerHTML = '<p class="empty">Comparing platform prices...</p>';

    try {
        const data = await apiRequest(
            `/grocery/weekly-list/${HOUSEHOLD_ID}/compare`
        );

        latestComparison = data;
        const platforms = data.comparison || [];

        if (!platforms.length) {
            container.innerHTML =
                '<p class="empty">No price comparison results available.</p>';
            return;
        }

        const sorted = [...platforms].sort(
            (a, b) => a.final_payable - b.final_payable
        );

        container.innerHTML = sorted.map(platform => {
            const isBest = platform.platform === data.cheapest_platform;

            return `
                <div class="platform-card ${isBest ? "best" : ""}">
                    ${isBest ? '<div class="best-label">✓ LOWEST ESTIMATED PRICE</div>' : ''}

                    <h3>${escapeHTML(platform.platform)}</h3>

                    <h2>₹${Number(platform.final_payable).toFixed(2)}</h2>

                    <div class="price-breakdown">
                        <div><span>Item subtotal</span><strong>₹${Number(platform.item_subtotal).toFixed(2)}</strong></div>
                        <div><span>Delivery fee</span><strong>₹${Number(platform.delivery_fee).toFixed(2)}</strong></div>
                        <div><span>Handling fee</span><strong>₹${Number(platform.handling_fee).toFixed(2)}</strong></div>
                        <div><span>Discount</span><strong class="discount">- ₹${Number(platform.discount).toFixed(2)}</strong></div>
                    </div>

                    <div class="coupon-info">
                        Coupon: ${escapeHTML(platform.coupon_code || "No coupon")}
                    </div>

                    <p class="item-detail">
                        ${escapeHTML(platform.coupon_message || "")}
                    </p>

                    <button class="primary-btn"
                        style="margin-top: 12px; width: 100%;"
                        onclick="selectPlatform('${encodeURIComponent(platform.platform)}')">
                        Select ${escapeHTML(platform.platform)} →
                    </button>
                </div>
            `;
        }).join("");

        showToast(`Cheapest platform: ${data.cheapest_platform}`);

    } catch (error) {
        console.error(error);
        container.innerHTML =
            '<p class="empty">Could not load price comparison.</p>';
    }
}

// SELECT PLATFORM & CREATE CART
async function selectPlatform(encodedPlatform) {
    const platformName = decodeURIComponent(encodedPlatform);

    if (!latestComparison || !Array.isArray(latestComparison.comparison)) {
        showToast("Please run price comparison first.");
        return;
    }

    const platformSummary = latestComparison.comparison.find(
        p => p.platform === platformName
    );

    if (!platformSummary) {
        showToast(`Could not find pricing details for ${platformName}.`);
        return;
    }

    const comparisonItems = Array.isArray(latestComparison.items)
        ? latestComparison.items
        : [];

    const cartItems = comparisonItems.map(item => ({
        name: item.name,
        quantity: item.quantity_needed,
        unit: item.unit,
        packs_needed: item.packs_needed,
        estimated_price: item.platform_prices?.[platformName] ?? 0
    }));

    const payload = {
        household_id: HOUSEHOLD_ID,
        platform: platformSummary.platform,
        items: cartItems,
        subtotal: Number(platformSummary.item_subtotal || 0),
        delivery_fee: Number(platformSummary.delivery_fee || 0),
        handling_fee: Number(platformSummary.handling_fee || 0),
        discount: Number(platformSummary.discount || 0),
        final_amount: Number(platformSummary.final_payable || 0)
    };

    try {
        const result = await apiRequest("/grocery/cart", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        currentCartId = result.cart_id;

        const cartCountEl = document.getElementById("cartCount");
        if (cartCountEl) {
            cartCountEl.textContent = cartItems.length;
        }

        showToast(`Cart created for ${platformName}!`);
        navigateTo("cart");

    } catch (error) {
        console.error("Create cart error:", error);
        showToast(error.message || "Could not create cart.");
    }
}

// MY CART: LOAD & RENDER
async function loadCurrentCart() {
    const container = document.getElementById("cartContent");
    const cartCountEl = document.getElementById("cartCount");

    if (!currentCartId) {
        if (cartCountEl) cartCountEl.textContent = "0";
        container.innerHTML = `
            <p class="empty">Your cart is empty. Compare prices and select a platform to create a cart.</p>
            <button class="primary-btn" onclick="navigateTo('comparison')">Go to Price Comparison →</button>
        `;
        return;
    }

    container.innerHTML = '<p class="empty">Loading your cart...</p>';

    try {
        const cart = await apiRequest(`/grocery/cart/${currentCartId}`);
        const items = Array.isArray(cart.items) ? cart.items : [];
        const status = cart.status || "PENDING_APPROVAL";
        const isPending = status === "PENDING_APPROVAL";

        if (cartCountEl) {
            cartCountEl.textContent = isPending ? items.length : 0;
        }

        const itemsHTML = items.length
            ? items.map(item => {
                const name = item.name || item.item_name || "Grocery item";
                const qty = item.quantity ?? item.quantity_needed ?? 0;
                const unit = item.unit || "";
                const packs = item.packs_needed
                    ? ` (${item.packs_needed} pack${item.packs_needed > 1 ? "s" : ""})`
                    : "";
                const price = item.estimated_price !== undefined
                    ? `₹${Number(item.estimated_price).toFixed(2)}`
                    : "";

                return `
                    <div class="item-row">
                        <div>
                            <div class="item-name">${escapeHTML(name)}</div>
                            <div class="item-detail">
                                Quantity: ${escapeHTML(formatQuantity(qty, unit))}${escapeHTML(packs)}
                            </div>
                        </div>
                        <strong>${escapeHTML(price)}</strong>
                    </div>
                `;
            }).join("")
            : '<p class="empty">No items found in this cart.</p>';

        const actionButtonsHTML = isPending
            ? `
                <div style="display: flex; gap: 12px; margin-top: 20px; flex-wrap: wrap;">
                    <button class="primary-btn" id="approveCartBtn" onclick="decideCurrentCart('APPROVED')">
                        ✓ Approve Cart
                    </button>
                    <button class="delete-btn" id="rejectCartBtn" onclick="decideCurrentCart('REJECTED')">
                        ✕ Reject Cart
                    </button>
                </div>
            `
            : `
                <div style="margin-top: 20px;">
                    <p class="item-detail">
                        Decision recorded: <strong>${escapeHTML(status.replaceAll("_", " "))}</strong>
                        ${status === "APPROVED" ? " (Simulated decision — no external order placed.)" : ""}
                    </p>
                    <button class="secondary-btn" style="margin-top: 10px;" onclick="navigateTo('orders')">
                        View in Order History →
                    </button>
                </div>
            `;

        container.innerHTML = `
            <div class="panel-heading" style="margin-bottom: 16px;">
                <div>
                    <p class="eyebrow">SELECTED PLATFORM (SIMULATED ESTIMATE)</p>
                    <h2>${escapeHTML(cart.platform)}</h2>
                    <p class="item-detail">Cart ID: ${escapeHTML(cart.cart_id)}</p>
                </div>
                <span class="order-status">${escapeHTML(status.replaceAll("_", " "))}</span>
            </div>

            <div class="item-list" style="margin-bottom: 20px;">
                ${itemsHTML}
            </div>

            <div class="price-breakdown" style="border-top: 1px solid #e5e7eb; padding-top: 16px;">
                <div><span>Item subtotal</span><strong>₹${Number(cart.subtotal || 0).toFixed(2)}</strong></div>
                <div><span>Delivery fee</span><strong>₹${Number(cart.delivery_fee || 0).toFixed(2)}</strong></div>
                <div><span>Handling fee</span><strong>₹${Number(cart.handling_fee || 0).toFixed(2)}</strong></div>
                <div><span>Discount</span><strong class="discount">- ₹${Number(cart.discount || 0).toFixed(2)}</strong></div>
                <div style="margin-top: 8px; font-size: 1.1rem;">
                    <span><strong>Final Payable Amount</strong></span>
                    <strong>₹${Number(cart.final_amount || 0).toFixed(2)}</strong>
                </div>
            </div>

            ${actionButtonsHTML}
        `;

    } catch (error) {
        console.error("Load cart error:", error);
        container.innerHTML = `
            <p class="empty">Could not load cart: ${escapeHTML(error.message)}</p>
        `;
    }
}

// MY CART: APPROVE OR REJECT
async function decideCurrentCart(decision) {
    if (!currentCartId) {
        showToast("No active cart to review.");
        return;
    }

    const approveBtn = document.getElementById("approveCartBtn");
    const rejectBtn = document.getElementById("rejectCartBtn");
    if (approveBtn) approveBtn.disabled = true;
    if (rejectBtn) rejectBtn.disabled = true;

    try {
        const result = await apiRequest(
            `/grocery/cart/${currentCartId}/decision`,
            {
                method: "POST",
                body: JSON.stringify({ decision })
            }
        );

        const cartCountEl = document.getElementById("cartCount");
        if (cartCountEl) cartCountEl.textContent = "0";

        showToast(result.message || `Cart ${decision.toLowerCase()}.`);

        await loadCurrentCart();
        await loadOrders();
        navigateTo("orders");

    } catch (error) {
        console.error("Cart decision error:", error);
        showToast(error.message || "Could not update cart status.");
        if (approveBtn) approveBtn.disabled = false;
        if (rejectBtn) rejectBtn.disabled = false;
    }
}

// ORDER HISTORY
async function loadOrders() {
    const container = document.getElementById("orderHistory");

    container.innerHTML = '<p class="empty">Loading order history...</p>';

    try {
        const data = await apiRequest(
            `/grocery/orders/${HOUSEHOLD_ID}`
        );

        const orders = data.orders || [];

        if (!orders.length) {
            container.innerHTML =
                '<p class="empty">No orders found yet. Your approved and rejected carts will appear here.</p>';
            return;
        }

        container.innerHTML = orders.map(order => {
            const items = Array.isArray(order.items) ? order.items : [];

            const itemHTML = items.length
                ? items.map(item => {
                    const name = item.name || item.item_name || "Grocery item";
                    const quantity =
                        item.quantity ??
                        item.quantity_needed ??
                        item.missing_quantity ??
                        0;
                    const unit = item.unit || "";

                    return `
                        <div class="order-product">
                            <span>${escapeHTML(name)}</span>
                            <strong>${escapeHTML(formatQuantity(quantity, unit))}</strong>
                        </div>
                    `;
                }).join("")
                : '<p class="empty">No item details saved for this order.</p>';

            const date = order.created_at
                ? new Date(order.created_at).toLocaleString("en-IN")
                : "Date unavailable";

            const status = order.status || "UNKNOWN";

            return `
                <details class="order-card">
                    <summary class="order-summary">
                        <div class="order-main">
                            <div class="order-title">
                                ${escapeHTML(order.platform || "Grocery Platform")}
                            </div>
                            <div class="order-meta">
                                Order: ${escapeHTML(order.order_id)}
                            </div>
                            <div class="order-meta">
                                ${escapeHTML(date)}
                            </div>
                        </div>

                        <div class="order-right">
                            <strong class="order-amount">
                                ₹${Number(order.final_amount || 0).toFixed(2)}
                            </strong>
                            <span class="order-status">
                                ${escapeHTML(status.replaceAll("_", " "))}
                            </span>
                            <span class="order-expand">View items ▾</span>
                        </div>
                    </summary>

                    <div class="order-details">
                        <h4>Items ordered</h4>
                        <div class="order-products">
                            ${itemHTML}
                        </div>

                        <div class="order-price-details">
                            <div>
                                <span>Subtotal</span>
                                <strong>₹${Number(order.subtotal || 0).toFixed(2)}</strong>
                            </div>
                            <div>
                                <span>Delivery fee</span>
                                <strong>₹${Number(order.delivery_fee || 0).toFixed(2)}</strong>
                            </div>
                            <div>
                                <span>Handling fee</span>
                                <strong>₹${Number(order.handling_fee || 0).toFixed(2)}</strong>
                            </div>
                            <div>
                                <span>Discount</span>
                                <strong>- ₹${Number(order.discount || 0).toFixed(2)}</strong>
                            </div>
                            <div class="order-total">
                                <span>Final amount</span>
                                <strong>₹${Number(order.final_amount || 0).toFixed(2)}</strong>
                            </div>
                        </div>

                        <p class="order-meta">
                            Cart ID: ${escapeHTML(order.cart_id)}
                        </p>
                    </div>
                </details>
            `;
        }).join("");

    } catch (error) {
        console.error("Order history error:", error);

        container.innerHTML = `
            <p class="empty">
                Could not load order history: ${escapeHTML(error.message)}
            </p>
        `;
    }
}

// STARTUP
checkBackend();
loadDashboard();