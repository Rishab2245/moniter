#!/usr/bin/env python3
"""
Traffic Simulator for Vibe Monitor Service
Generates realistic traffic patterns to populate monitoring data
"""

import requests
import time
import random
import threading
import json
from concurrent.futures import ThreadPoolExecutor
import argparse

class TrafficSimulator:
    def __init__(self, base_url="http://localhost:8000", max_workers=10):
        self.base_url = base_url
        self.max_workers = max_workers
        self.session = requests.Session()
        self.running = False
        
        # Traffic patterns
        self.endpoints = [
            {"path": "/", "method": "GET", "weight": 30},
            {"path": "/health", "method": "GET", "weight": 20},
            {"path": "/users", "method": "POST", "weight": 15},
            {"path": "/users/user_1234", "method": "GET", "weight": 20},
            {"path": "/slow", "method": "GET", "weight": 5},
            {"path": "/error", "method": "GET", "weight": 5},
            {"path": "/metrics-summary", "method": "GET", "weight": 5}
        ]
        
        # Sample user data for POST requests
        self.sample_users = [
            {"name": "Alice Johnson", "email": "alice@example.com", "age": 28},
            {"name": "Bob Smith", "email": "bob@example.com", "age": 35},
            {"name": "Carol Davis", "email": "carol@example.com", "age": 42},
            {"name": "David Wilson", "email": "david@example.com", "age": 31},
            {"name": "Eva Brown", "email": "eva@example.com", "age": 26}
        ]

    def make_request(self, endpoint):
        """Make a single request to the specified endpoint"""
        try:
            url = f"{self.base_url}{endpoint['path']}"
            
            if endpoint["method"] == "GET":
                response = self.session.get(url, timeout=10)
            elif endpoint["method"] == "POST" and endpoint["path"] == "/users":
                user_data = random.choice(self.sample_users)
                response = self.session.post(url, json=user_data, timeout=10)
            else:
                response = self.session.request(endpoint["method"], url, timeout=10)
            
            print(f"✓ {endpoint['method']} {endpoint['path']} -> {response.status_code}")
            return response.status_code
            
        except requests.exceptions.RequestException as e:
            print(f"✗ {endpoint['method']} {endpoint['path']} -> Error: {e}")
            return None

    def weighted_choice(self):
        """Select an endpoint based on weights"""
        total_weight = sum(ep["weight"] for ep in self.endpoints)
        r = random.uniform(0, total_weight)
        upto = 0
        for endpoint in self.endpoints:
            if upto + endpoint["weight"] >= r:
                return endpoint
            upto += endpoint["weight"]
        return self.endpoints[-1]

    def generate_burst_traffic(self, duration=30, requests_per_second=5):
        """Generate burst traffic for a specified duration"""
        print(f"🚀 Starting burst traffic: {requests_per_second} req/s for {duration}s")
        
        end_time = time.time() + duration
        request_interval = 1.0 / requests_per_second
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            while time.time() < end_time and self.running:
                endpoint = self.weighted_choice()
                executor.submit(self.make_request, endpoint)
                time.sleep(request_interval)

    def generate_steady_traffic(self, duration=300, base_rps=2):
        """Generate steady background traffic with occasional spikes"""
        print(f"📈 Starting steady traffic: ~{base_rps} req/s for {duration}s")
        
        end_time = time.time() + duration
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            while time.time() < end_time and self.running:
                # Determine current RPS (with occasional spikes)
                if random.random() < 0.1:  # 10% chance of spike
                    current_rps = base_rps * random.uniform(3, 8)
                    print(f"🔥 Traffic spike: {current_rps:.1f} req/s")
                else:
                    current_rps = base_rps * random.uniform(0.5, 1.5)
                
                request_interval = 1.0 / current_rps
                
                # Send requests for this interval
                interval_end = time.time() + 10  # 10-second intervals
                while time.time() < interval_end and time.time() < end_time and self.running:
                    endpoint = self.weighted_choice()
                    executor.submit(self.make_request, endpoint)
                    time.sleep(request_interval)

    def run_load_test(self, duration=60, max_rps=20):
        """Run a load test with gradually increasing traffic"""
        print(f"⚡ Starting load test: ramping up to {max_rps} req/s over {duration}s")
        
        start_time = time.time()
        end_time = start_time + duration
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            while time.time() < end_time and self.running:
                # Calculate current RPS based on progress
                progress = (time.time() - start_time) / duration
                current_rps = 1 + (max_rps - 1) * progress
                
                request_interval = 1.0 / current_rps
                
                endpoint = self.weighted_choice()
                executor.submit(self.make_request, endpoint)
                time.sleep(request_interval)

    def run_mixed_scenario(self, duration=600):
        """Run a mixed scenario with different traffic patterns"""
        print(f"🎭 Starting mixed scenario for {duration}s")
        
        scenarios = [
            ("steady", 120, {"base_rps": 2}),
            ("burst", 30, {"requests_per_second": 10}),
            ("steady", 180, {"base_rps": 1}),
            ("load_test", 60, {"max_rps": 15}),
            ("burst", 45, {"requests_per_second": 8}),
            ("steady", 165, {"base_rps": 3})
        ]
        
        for scenario_type, scenario_duration, kwargs in scenarios:
            if not self.running:
                break
                
            print(f"\n--- Running {scenario_type} scenario for {scenario_duration}s ---")
            
            if scenario_type == "steady":
                self.generate_steady_traffic(scenario_duration, **kwargs)
            elif scenario_type == "burst":
                self.generate_burst_traffic(scenario_duration, **kwargs)
            elif scenario_type == "load_test":
                self.run_load_test(scenario_duration, **kwargs)
            
            if self.running:
                print(f"--- Completed {scenario_type} scenario ---\n")

    def start(self, scenario="mixed", duration=600, **kwargs):
        """Start the traffic simulation"""
        self.running = True
        
        print(f"🎯 Starting traffic simulation...")
        print(f"📍 Target: {self.base_url}")
        print(f"🎬 Scenario: {scenario}")
        print(f"⏱️  Duration: {duration}s")
        print("=" * 50)
        
        try:
            if scenario == "burst":
                self.generate_burst_traffic(duration, kwargs.get("rps", 5))
            elif scenario == "steady":
                self.generate_steady_traffic(duration, kwargs.get("rps", 2))
            elif scenario == "load":
                self.run_load_test(duration, kwargs.get("max_rps", 20))
            elif scenario == "mixed":
                self.run_mixed_scenario(duration)
            else:
                print(f"Unknown scenario: {scenario}")
                
        except KeyboardInterrupt:
            print("\n🛑 Traffic simulation interrupted by user")
        finally:
            self.running = False
            print("🏁 Traffic simulation completed")

def main():
    parser = argparse.ArgumentParser(description="Traffic Simulator for Vibe Monitor Service")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL of the service")
    parser.add_argument("--scenario", choices=["burst", "steady", "load", "mixed"], 
                       default="mixed", help="Traffic scenario to run")
    parser.add_argument("--duration", type=int, default=600, help="Duration in seconds")
    parser.add_argument("--rps", type=int, default=5, help="Requests per second (for burst/steady)")
    parser.add_argument("--max-rps", type=int, default=20, help="Max RPS for load test")
    parser.add_argument("--workers", type=int, default=10, help="Max concurrent workers")
    
    args = parser.parse_args()
    
    simulator = TrafficSimulator(args.url, args.workers)
    
    kwargs = {}
    if args.scenario in ["burst", "steady"]:
        kwargs["rps"] = args.rps
    elif args.scenario == "load":
        kwargs["max_rps"] = args.max_rps
    
    simulator.start(args.scenario, args.duration, **kwargs)

if __name__ == "__main__":
    main()

