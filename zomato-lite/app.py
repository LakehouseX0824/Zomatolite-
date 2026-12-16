import json
import os
import streamlit as st
from databricks.sdk import WorkspaceClient

CATALOG_SCHEMA = "rag_chatbot_dev.zomato_app"
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID")

st.set_page_config(page_title="Zomato Lite", page_icon="🍽️", layout="wide")

@st.cache_resource
def get_workspace_client():
    return WorkspaceClient()

def sql_literal(value):
    return "'" + str(value).replace("'", "''") + "'"

def run_sql(statement):
    if not WAREHOUSE_ID:
        st.error("Missing DATABRICKS_WAREHOUSE_ID app environment variable.")
        st.stop()
    response = get_workspace_client().statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        statement=statement,
        wait_timeout="30s",
    )
    state = getattr(response.status, "state", None)
    state = getattr(state, "value", state)
    if state != "SUCCEEDED":
        raise RuntimeError(f"Databricks SQL statement did not succeed: {state}")
    if not response.result or not response.result.data_array:
        return []
    columns = [c.name for c in response.manifest.schema.columns]
    return [dict(zip(columns, row)) for row in response.result.data_array]

def call_procedure(sql):
    return run_sql(sql)

st.title("🍽️ Zomato Lite")
st.caption("A minimal food-ordering demo powered by Databricks SQL stored procedures.")

with st.sidebar:
    st.header("Your details")
    customer_name = st.text_input("Name")
    customer_phone = st.text_input("Phone number")
    st.divider()
    page = st.radio("Navigate", ["Discover", "My orders"])

if "cart" not in st.session_state:
    st.session_state.cart = {}
if "cart_restaurant" not in st.session_state:
    st.session_state.cart_restaurant = None

if page == "Discover":
    search = st.text_input("Search restaurants or cuisine", placeholder="Try biryani, dosa, pizza...")
    try:
        restaurants = call_procedure(
            f"CALL {CATALOG_SCHEMA}.get_restaurants({sql_literal(search) if search else 'NULL'})"
        )
    except Exception as exc:
        st.error(f"Could not load restaurants: {exc}")
        st.stop()

    st.subheader("Restaurants")
    if not restaurants:
        st.info("No restaurants found.")
    for restaurant in restaurants:
        rid = int(restaurant["restaurant_id"])
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.subheader(restaurant["restaurant_name"])
                st.caption(
                    f'{restaurant["cuisine"]} · ⭐ {restaurant["rating"]} · '
                    f'{restaurant["delivery_minutes"]} min · '
                    f'₹{restaurant["delivery_fee"]} delivery'
                )
            with right:
                if st.button("View menu", key=f"menu_{rid}"):
                    st.session_state.selected_restaurant = rid
                    st.session_state.cart_restaurant = rid
                    st.session_state.cart = {}

    selected_id = st.session_state.get("selected_restaurant")
    if selected_id:
        selected = next((r for r in restaurants if int(r["restaurant_id"]) == selected_id), None)
        if selected is None:
            selected_name = f"Restaurant #{selected_id}"
        else:
            selected_name = selected["restaurant_name"]
        st.divider()
        st.subheader(f"Menu · {selected_name}")
        try:
            menu = call_procedure(f"CALL {CATALOG_SCHEMA}.get_menu({selected_id})")
        except Exception as exc:
            st.error(f"Could not load menu: {exc}")
            menu = []

        for item in menu:
            mid = int(item["menu_item_id"])
            cols = st.columns([4, 1, 1])
            cols[0].write(f"**{item['item_name']}**  \n₹{item['price']}")
            qty = st.session_state.cart.get(mid, 0)
            if cols[1].button("−", key=f"minus_{mid}"):
                if qty <= 1:
                    st.session_state.cart.pop(mid, None)
                else:
                    st.session_state.cart[mid] = qty - 1
                st.rerun()
            cols[2].write(f"**{qty}**")
            if cols[2].button("+", key=f"plus_{mid}"):
                st.session_state.cart[mid] = qty + 1
                st.rerun()

        if st.session_state.cart:
            menu_by_id = {int(x["menu_item_id"]): x for x in menu}
            total = sum(float(menu_by_id[k]["price"]) * q for k, q in st.session_state.cart.items() if k in menu_by_id)
            st.markdown(f"### Cart total: ₹{total:.2f}")
            with st.form("checkout_form"):
                st.write("Place your order")
                submitted = st.form_submit_button("Place order", type="primary")
            if submitted:
                if not customer_name.strip() or not customer_phone.strip():
                    st.warning("Enter your name and phone number in the sidebar.")
                else:
                    payload = [
                        {"menu_item_id": int(k), "quantity": int(v)}
                        for k, v in st.session_state.cart.items()
                    ]
                    payload_sql = sql_literal(json.dumps(payload, separators=(",", ":")))
                    try:
                        result = call_procedure(
                            f"CALL {CATALOG_SCHEMA}.create_order("
                            f"{sql_literal(customer_name)}, {sql_literal(customer_phone)}, "
                            f"{selected_id}, {payload_sql})"
                        )
                        if result:
                            st.success(f"Order placed! Order ID: {result[0]['order_id']}")
                            st.session_state.cart = {}
                        else:
                            st.error("Order could not be placed. Check restaurant and menu availability.")
                    except Exception as exc:
                        st.error(f"Order failed: {exc}")

else:
    st.subheader("My orders")
    if not customer_phone.strip():
        st.info("Enter your phone number in the sidebar to view order history.")
    else:
        try:
            history = call_procedure(
                f"CALL {CATALOG_SCHEMA}.get_order_history({sql_literal(customer_phone)})"
            )
            if history:
                st.dataframe(history, use_container_width=True, hide_index=True)
            else:
                st.info("No orders found for this phone number.")
        except Exception as exc:
            st.error(f"Could not load order history: {exc}")

st.caption("Demo application. Sample restaurants and menu prices are illustrative; no real restaurant fulfilment or payment processing is connected.")
