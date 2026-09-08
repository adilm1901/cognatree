import os
import logging
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class Neo4jConnection:
    """
    Manages the connection to the Neo4j graph database and handles the initialization
    of the schema required for tracing diachronic etymological ancestries.
    """

    def __init__(self, uri, user, pwd):
        self.__uri = uri
        self.__user = user
        self.__pwd = pwd
        self.__driver = None
        try:
            self.__driver = GraphDatabase.driver(self.__uri, auth=(self.__user, self.__pwd))
        except Exception as e:
            logger.error("Failed to create the driver: %s", e)

    @property
    def driver(self):
        """Safely exposes the private Neo4j driver for API sessions."""
        return self.__driver

    def close(self):
        """Closes the active database connection."""
        if self.__driver is not None:
            self.__driver.close()

    def initialize_schema(self):
        query = """
        CREATE CONSTRAINT word_node_uid IF NOT EXISTS 
        FOR (n:WordNode) REQUIRE n.uid IS UNIQUE;
        """
        self.query(query)
        logger.info("Neo4j schema constraints initialized successfully.")

    def execute_transaction(self, transaction_function, *args, **kwargs):
        assert self.__driver is not None, "Driver not initialized!"
        with self.__driver.session() as session:
            return session.execute_write(transaction_function, *args, **kwargs)

    def query(self, query, parameters=None, db=None):
        assert self.__driver is not None, "Driver not initialized!"
        session = None
        response = None
        try:
            session = self.__driver.session(database=db) if db is not None else self.__driver.session()
            response = list(session.run(query, parameters))
        except Exception as e:
            logger.error("Query failed: %s", e)
        finally:
            if session is not None:
                session.close()
        return response


# Credentials come entirely from .env — no hardcoded fallbacks
db_conn = Neo4jConnection(
    uri=os.getenv("NEO4J_URI"),
    user=os.getenv("NEO4J_USER"),
    pwd=os.getenv("NEO4J_PASSWORD")
)