import azure.functions as func
from azure.functions import AsgiMiddleware
from app.main import app

app_func = func.FunctionApp()

@app_func.route(route="{*route}", methods=["GET", "POST"])
def main(req: func.HttpRequest, context: func.Context):
    return AsgiMiddleware(app).handle(req, context)
