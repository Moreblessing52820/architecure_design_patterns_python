import json

class DatabaseAdapter:

    def read(self, file_path):
        with open(file_path, "r") as file:
            return json.load(file)

    def write(self, file_path, data):
        with open(file_path, "w") as file:
            json.dump(data, file, indent=2)
