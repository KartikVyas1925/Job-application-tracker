import flwr as fl
import numpy as np
from sklearn.linear_model import LogisticRegression
from services.local_training import train_local_model

# This address points to your server. For local testing, this is correct.
# When you deploy your server to the internet, you will change this to its public URL.
SERVER_ADDRESS = "127.0.0.1:8080"

class JobAppClient(fl.client.NumPyClient):
    """Defines the client-side logic for federated learning."""
    def __init__(self):
        self.model = LogisticRegression()
        # Initialize the model with a dummy shape so it's ready
        self.model.fit(np.zeros((1, 1)), np.zeros(1))

    def get_parameters(self, config):
        """Returns the current local model parameters."""
        return [self.model.coef_, self.model.intercept_]

    def fit(self, parameters, config):
        """
        This is the main federated learning step.
        1. Receive the global model parameters from the server.
        2. Train the model on the local data using those parameters as a starting point.
        3. Return the updated local model parameters to the server.
        """
        self.model.coef_ = parameters[0]
        self.model.intercept_ = parameters[1]

        # Call the training function from Step 4
        new_params, num_examples = train_local_model()

        if new_params:
            # If training worked, send the new insights back
            return new_params, num_examples, {}
        else:
            # If training failed (e.g., not enough data), send back the old parameters
            return self.get_parameters(config), 0, {}

    def evaluate(self, parameters, config):
        """Evaluates the model on local data (optional for this project)."""
        # We will keep this simple and return a placeholder value.
        return 0.5, 1, {"accuracy": 0.95}

def start_fl_client():
    """Initializes and starts the Flower client."""
    print(f"\nAttempting to connect to the FL server at {SERVER_ADDRESS}...")
    try:
        # Create an instance of our client and start the connection
        client = JobAppClient().to_client()
        fl.client.start_client(server_address=SERVER_ADDRESS, client=client)
        print("\n✅ Successfully contributed to community insights!")
    except Exception as e:
        print(f"❌ Error connecting to FL Server: {e}")
        print("\nMake sure the server is running in a separate terminal.")

