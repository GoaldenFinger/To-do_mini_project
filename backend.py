
from flask import Flask, render_template, request, jsonify
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv
import os

app = Flask(__name__)

# Load MongoDB connection details from .env
load_dotenv()

mongo_url = os.getenv("MONGO_URI")

# Connect to MongoDB
client = MongoClient(mongo_url, serverSelectionTimeoutMS=5000)

# Select database and collection
database = client["todo_database"]
tasks_collection = database["tasks"]

# Available task statuses
statuses = ["To-Do", "In-Progress", "Review", "Test", "Done"]


# Check MongoDB connection
def connect_db():
    client.admin.command("ping")
    return True


# Convert MongoDB task into normal Python dictionary
def format_task(task):
    return {
        "id": str(task["_id"]),
        "name": task["name"],
        "description": task.get("description", ""),
        "status": task["status"]
    }


# Open homepage
@app.route("/")
def home():
    return render_template("front.html")


# Get all tasks
@app.route("/api/tasks", methods=["GET"])
def get_tasks():

    tasks = tasks_collection.find().sort("_id", -1)

    task_list = []

    for task in tasks:
        task_list.append(format_task(task))

    return jsonify(task_list)


# Add a new task
@app.route("/api/tasks", methods=["POST"])
def add_task():

    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid task data"}), 400

    name = data.get("name", "")
    description = data.get("description", "")

    if not isinstance(name, str) or not isinstance(description, str):
        return jsonify({"error": "Invalid task details"}), 400

    name = name.strip()
    description = description.strip()

    # Check if task name is empty
    if name == "":
        return jsonify({"error": "Task name is required"}), 400

    # Create task document
    new_task = {
        "name": name,
        "description": description,
        "status": "To-Do"
    }

    # Save task in MongoDB
    result = tasks_collection.insert_one(new_task)

    # Get newly created task
    new_task["_id"] = result.inserted_id

    return jsonify(format_task(new_task)), 201


# Update task status
@app.route("/api/tasks/<task_id>", methods=["PATCH"])
def update_task(task_id):

    data = request.get_json(silent=True) or {}

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data"}), 400

    new_status = data.get("status")

    # Check if status is valid
    if new_status not in statuses:
        return jsonify({"error": "Invalid status"}), 400

    # Check whether the ID is valid
    if not ObjectId.is_valid(task_id):
        return jsonify({"error": "Invalid task ID"}), 400

    # Update task in MongoDB
    result = tasks_collection.update_one(
        {"_id": ObjectId(task_id)},
        {"$set": {"status": new_status}}
    )

    if result.matched_count == 0:
        return jsonify({"error": "Task not found"}), 404

    return jsonify({
        "message": "Task updated successfully"
    })


# Delete a task
@app.route("/api/tasks/<task_id>", methods=["DELETE"])
def delete_task(task_id):

    # Check whether the ID is valid
    if not ObjectId.is_valid(task_id):
        return jsonify({"error": "Invalid task ID"}), 400

    # Delete task from MongoDB
    result = tasks_collection.delete_one(
        {"_id": ObjectId(task_id)}
    )

    if result.deleted_count == 0:
        return jsonify({"error": "Task not found"}), 404

    return jsonify({
        "message": "Task deleted successfully"
    })


# Start Flask application
if __name__ == "__main__":

    try:
        connect_db()
        print("MongoDB connected successfully!")
        print("Starting To-Do List application...")

        app.run(debug=True)

    except Exception as error:
        print("MongoDB connection failed!")
        print(error)

    finally:
        client.close()
