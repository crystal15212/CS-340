# CRUD_Python_Module_ProjectTwo.py

from pymongo import MongoClient
from pymongo.errors import OperationFailure, PyMongoError

class AnimalShelter(object):
    """ CRUD operations for Animal collection in MongoDB """

    def __init__(self, user, passwd, host, port, database, collection):
        """
        Initializes MongoDB using parameters passed in.
        Tries authSource=application DB first (aac), then falls back to admin.
        """
        USER = user
        PASS = passwd
        HOST = host
        PORT = int(port)
        DB   = database
        COL  = collection

        # Attempt to auth against the target DB, then fall back to admin.
        uri_app   = f"mongodb://{USER}:{PASS}@{HOST}:{PORT}/{DB}?authSource={DB}"
        uri_admin = f"mongodb://{USER}:{PASS}@{HOST}:{PORT}/admin?authSource=admin"

        last_err = None
        for uri, ping_db in [(uri_app, DB), (uri_admin, "admin")]:
            try:
                client = MongoClient(uri, serverSelectionTimeoutMS=8000)
                client[ping_db].command("ping")  # fail fast on bad auth
                self.client = client
                self.database = self.client[DB]
                self.collection = self.database[COL]
                return
            except Exception as e:
                last_err = e

        raise RuntimeError(f"Mongo connection failed: {last_err}")

    # Return next available record number
    def getNextRecordNum(self):
        """
        Finds the highest rec_num and returns next integer. Starts at 1 if empty.
        """
        cur = self.collection.find().sort([("rec_num", -1)]).limit(1)
        docs = list(cur)
        if docs:
            return int(docs[0].get("rec_num", 0)) + 1
        return 1

    # C: Create (accept dict or list of dicts)
    def create(self, data):
        """
        Inserts one or more documents.
        - Accepts a dict or list of dicts
        - Strips '_id' if present
        - Assigns sequential 'rec_num'
        Returns True on success.
        """
        if data is None:
            raise Exception("Nothing to save, because data parameter is empty")

        docs = data if isinstance(data, list) else [data]
        try:
            for doc in docs:
                doc.pop("_id", None)          # avoid duplicate key from clones
                doc.pop("rec_num", None)      # always reassign
                doc["rec_num"] = self.getNextRecordNum()
                self.collection.insert_one(doc)
            return True
        except PyMongoError as exc:
            print(f"ERROR during create: {exc}")
            return False

    # R: Read (supports projection)
    def read(self, filter_doc, projection=None):
        """
        Returns a list of documents.
        :param filter_doc: dict filter ({} for all). If None, returns [first_doc] for compatibility.
        :param projection: optional dict, e.g., {'_id': 0}
        """
        try:
            if filter_doc is not None:
                cursor = self.collection.find(filter_doc, projection)
                return list(cursor)
            else:
                first = self.collection.find_one({}, projection)
                return [first] if first else []
        except PyMongoError as exc:
            print(f"ERROR during read: {exc}")
            return []

    # U: Update
    def update(self, query, update_doc):
        """
        Updates documents matching 'query' with 'update_doc' (e.g., {'$set': {...}})
        Returns number modified.
        """
        try:
            ret = self.collection.update_many(query, update_doc)
            return ret.modified_count
        except PyMongoError as exc:
            print(f"ERROR during update: {exc}")
            return 0

    # D: Delete
    def delete(self, query):
        """
        Deletes documents matching 'query'.
        Returns number deleted.
        """
        try:
            ret = self.collection.delete_many(query)
            return ret.deleted_count
        except PyMongoError as exc:
            print(f"ERROR during delete: {exc}")
            return 0

    # Simple connection test
    def con_test(self):
        return self.collection.find_one()


# Optional self-test
if __name__ == "__main__":
    print("Main Method")
    print("Setting up Database Connection")
    db = AnimalShelter('aacuser', 'SNHU1234', '127.0.0.1', 27017, 'aac', 'animals')

    print("Connection Test")
    print(db.con_test())

    print("Read Test - no param")
    print(db.read(None))

    print("Read Test - breed")
    rec = db.read({ "breed" : "Labrador Retriever Mix" })
    print(len(rec))
    for i in range(min(5, len(rec))):
        print(rec[i])

    print("Record Number Test")
    print(db.getNextRecordNum())

    print("Testing in create: (main)")
    dummyRec = []
    if rec:
        clone = dict(rec[0])
        clone.pop("_id", None)
        clone.pop("rec_num", None)
        clone["animal_id"] = "ZZZPROJECT2TEST"
        dummyRec.append(clone)
        result = db.create(dummyRec)
        print("Create Result:", result)

        print("Testing Update:")
        retVal = db.update({ "animal_id": "ZZZPROJECT2TEST" }, { "$set": { "note": "updated in main()" }})
        print("%d records updated." % retVal)

        print("Testing removal of last document added...")
        retVal = db.delete({ "animal_id": "ZZZPROJECT2TEST" })
        print("%d records deleted from the collection." % retVal)