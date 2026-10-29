
.PHONY: dash_app
# Run the Dash app
dash_app:
	uv run --project dash_app --env-file .env dash-app