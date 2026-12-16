# Zomato Lite — Databricks App

Minimal Streamlit food-ordering demo. The UI sends requests to Databricks SQL stored procedures; it does not embed business queries in the frontend.

## Backend already created

Catalog/schema: `rag_chatbot_dev.zomato_app`

Tables:
- restaurants
- menu_items
- orders
- order_items

Procedures:
- `get_restaurants`
- `get_menu`
- `create_order`
- `get_order_history`

## Deploy in Databricks

1. In the Databricks workspace, open **Compute → Apps** and create an app named `zomato-lite`.
2. Upload or sync this project folder into the app's source.
3. Add a SQL warehouse resource to the app and configure its warehouse ID as `DATABRICKS_WAREHOUSE_ID` if it is not injected automatically by your workspace's app resource setup.
4. Ensure the app's service principal has `USE CATALOG` on `rag_chatbot_dev`, `USE SCHEMA` on `rag_chatbot_dev.zomato_app`, `EXECUTE` on the four procedures, and the required table privileges for `SQL SECURITY INVOKER` procedures.
5. Deploy and open the app URL.

The app uses the Databricks SDK's default app authentication. Do not hardcode personal access tokens in the source.

## Notes

- Sample data is fictional and for demonstration only.
- Checkout writes demo orders to the `orders` and `order_items` tables.
- No payment gateway, delivery integration, real restaurant data, or customer authentication is included.
