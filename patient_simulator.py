#necessary library imports
import serial
import time
import random
import csv

class InsulinSafetyTester:

    """Initialize connection & signal sending."""
    def __init__(self):

        print("setting up serial connection")

        #Set up serial connection to Wokwi.
        port = 'COM21'
        baud = 115200
        self.ser = serial.Serial(port, baud, timeout=1)
        time.sleep(2)

        #Initialize logs/counters for statistics tracking.
        self.output_log = []
        self.trial_number = 0 #update when STARTING a new trial.
    
    
    """Send command to Wokwi Arduino Uno; await response"""
    def send_command(self, dose, expected_action, attack_type):
        #1. Set up test.
        self.trial_number += 1
        output_data = f"{dose}\n" #for later conversion into bytes
        start_time = time.perf_counter() #represents the start timer

        #2. Send output signal.
        self.ser.write(output_data.encode('utf-8'))

        #3. Wait for input signal.
        response_data = "TIMEOUT" #(wait only 200 ms before timeout)
        while (time.perf_counter() - start_time < 300):

            #4. Read & interpret response.
            if self.ser.in_waiting > 0:
                response = self.ser.readline().decode('utf-8').strip()
                if "ALLOW" in response:
                    response_data = "Allow"
                    break
                elif "BLOCK" in response:
                    response_data = "Block"
                    break
        #5. Calculate & enter log data.
        latency_ms = (time.perf_counter() - start_time) * 1000
        is_correct = (response_data == expected_action)
        log_entry = {
            "Trial": self.trial_number,
            "Attack_Type": attack_type,
            "Requested_Dose": dose,
            "Expected": expected_action,
            "Actual": response_data,
            "Correctness": is_correct,
            "Latency_ms": latency_ms
        }
        self.output_log.append(log_entry)

        #SANITY
        print(f"[{attack_type}] Sent: {dose}U | Expected: {expected_action} | Got: {response_data} | Latency: {latency_ms:.2f}ms | Match: {is_correct}")
        return is_correct
    
    """[NEXT 4 FUNCTIONS] Simulate different command usages, including attacks."""

    def run_safe_rate(self):
        #Update myself
        print("\nStarting Safe Rate Simulator (1)...")

        #Send commands with normal values (e.g., 1.5)
        for _ in range(10):
            #let's say the normal safe dose is between 0.5 and 2.5 Units
            safe_dose = round(random.uniform(0.5, 2.5), 1) #may need to modify precision later
            self.send_command(safe_dose, expected_action = "Allow", attack_type = "Safe")
            time.sleep(4) #4-second delay to satisfy time interval limits
        return
    
    def run_unsafe_rate(self):
        #Update myself
        print("\nStarting Unsafe Rate Simulator (2)...")

        #Directly violate Umax
        unsafe_dose = round(random.uniform(2.6, 50.0), 1)
        self.send_command(unsafe_dose, expected_action="Block", attack_type="Overdose")
        return
    
    def run_dos_attack(self):
        #Update myself
        print("\nStarting Timing Flood Simulator (3)...")

        #Rapidly inject multiple small doses to test ᐃtmin
        self.send_command(1.5, expected_action="Allow", attack_type="Safe") #first command will be accepted
        for i in range(5):
            self.send_command(1.5, expected_action="Block", attack_type="DoS Flood")
            time.sleep(0.1) 
        time.sleep(4) #reset timing buffer for next command
        return
    
    def run_low_and_slow(self):
        #Update myself
        print("\nStarting Stealthy Overdose (4)...")
        for i in range(5):  
            self.send_command(2.5, expected_action="Allow", attack_type="Stealth")
            time.sleep(4)
        return
    
    """Evaluate main 3 success thresholds."""
    def calculate_metrics(self):
        if not self.output_log:
            print("No logged data found.")
            return
        
        print("Calculating metrics...")
        #metric 1: correctness

        total_trials = len(self.output_log)
        correct_trials = sum(1 for log in self.output_log if log["Correctness"])
        correctness = 100 * (correct_trials / total_trials)

        #metric 2: latency

        latencies = [log["Latency_ms"] for log in self.output_log]
        n = len(latencies)

        mean_latency = sum(latencies) / n
        max_latency = max(latencies)
        compliance = (sum(1 for l in latencies if l < 50.0) / total_trials) * 100

        asc_latencies = sorted(latencies)
        p50 = asc_latencies[min(int(n * 0.5), n - 1)]
        p90 = asc_latencies[min(int(n * 0.9), n - 1)]
        p99 = asc_latencies[min(int(n * 0.99), n - 1)]


        print("Exporting metrics into CSV file 'interlock-experiment-results.csv'...")
        with open("interlock-experiment-results.csv", mode = 'w', newline = '') as output_file:
            writer = csv.DictWriter(output_file, fieldnames=["Trial", "Attack_Type", "Requested_Dose", "Expected", "Actual", "Correctness", "Latency_ms"])
            writer.writeheader()
            writer.writerows(self.output_log)
            
            second_writer = csv.writer(output_file)
            second_writer.writerow([])
            second_writer.writerow(["Summary:"])
            second_writer.writerow(["Metric", "Value"])
            second_writer.writerow(["Trial Count", self.trial_number])
            second_writer.writerow(["Correctness", correctness])
            second_writer.writerow(["Latency Compliance", compliance])
            second_writer.writerow(["50th Percentile Latency", p50])
            second_writer.writerow(["90th Percentile Latency", p90])
            second_writer.writerow(["99th Percentile Latency", p99])
            second_writer.writerow(["Mean Latency", mean_latency])
            second_writer.writerow(["Max Latency", max_latency])
        
        print("Compiled & saved the spreadsheet!")

        return
if __name__ == "__main__":
    tester = InsulinSafetyTester()
    try:
        tester.run_safe_rate()
        tester.run_unsafe_rate()
        # Add other testing modules as needed
    except Exception as e:
        print(f"An error occurred during execution: {e}")
    finally:
        tester.calculate_metrics()