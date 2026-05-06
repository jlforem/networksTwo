import socket
import threading
import json
import time
import sys
import os


def clear():
    os.system("cls" if os.name == "nt" else "clear")


class Router:
    def __init__(self, config_file):
        with open(config_file, "r") as f:
            config = json.load(f)

        self.name = config["name"]
        self.port = config["port"]
        self.neighbors = config["neighbors"]

        # destination -> (cost, next_hop)
        self.routing_table = {
            self.name: (0, self.name)
        }

        # Add directly connected neighbours
        for neighbor, info in self.neighbors.items():
            self.routing_table[neighbor] = (info["cost"], neighbor)

    def start(self):
        threading.Thread(target=self.listen, daemon=True).start()
        threading.Thread(target=self.send_updates, daemon=True).start()

        while True:
            self.print_table()
            time.sleep(3)

    def listen(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("localhost", self.port))

        while True:
            data, _ = sock.recvfrom(4096)
            message = json.loads(data.decode())
            self.update_table(message)

    def send_updates(self):
        while True:
            message = json.dumps({
                "sender": self.name,
                "table": {
                    dest: cost
                    for dest, (cost, next_hop) in self.routing_table.items()
                }
            })

            for neighbor, info in self.neighbors.items():
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.sendto(message.encode(), ("localhost", info["port"]))

                #print(f"\n[{self.name}] Sending update to {neighbor}")
                #print(message)

                sock.close()

            time.sleep(2)

    def update_table(self, message):
        sender = message["sender"]
        sender_table = message["table"]

        # Ignore messages from routers that are not direct neighbours
        if sender not in self.neighbors:
            return

        cost_to_sender = self.neighbors[sender]["cost"]

        for destination, advertised_cost in sender_table.items():
            new_cost = cost_to_sender + advertised_cost

            # Do not replace route to self
            if destination == self.name:
                continue

            if destination not in self.routing_table:
                self.routing_table[destination] = (new_cost, sender)

            else:
                current_cost, current_next_hop = self.routing_table[destination]

                if new_cost < current_cost:
                    self.routing_table[destination] = (new_cost, sender)

    def print_table(self):
        clear()
        print("========================")
        print(f"Router {self.name} Routing Table")
        print("========================")
        print(f"{'Destination':<12} | {'Cost':<5} | {'Next Hop'}")
        print("-----------------------------")

        for destination, (cost, next_hop) in sorted(self.routing_table.items()):
            print(f"{destination:<12} | {cost:<5} | {next_hop}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python router.py <config_file>")
        sys.exit(1)

    router = Router(sys.argv[1])
    router.start()