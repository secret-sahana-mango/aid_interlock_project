# A Hardware-Enforced Safety Interlock for Automated Insulin Pumps

_Recognized with Commended Distinction (Top 10% Nationally) in the 2025-2026 MIT THINK Scholars Program._
_Originally developed during Winter 2025 for the MIT THINK competition; migrated here for portfolio archival_

## Background & motivation

Automated Insulin Delivery (AID) systems continuously calculate and deliver insulin doses based on glucose sensor readings. Such systems enhance patient convenience, reduce clinical workload, and improve health outcomes, particularly for chronically ill patients who benefit from real-time, personalized care. Despite these advantages, closed-loop medical devices also introduce significant cybersecurity and safety vulnerabilities: malfunctioning algorithms, software errors, or deliberate cyberattacks could lead to unsafe therapy commands, compromising patient safety. Current devices rely heavily on software-based safeguards, which can fail or be circumvented.

Defense-in-depth strategies suggest that multiple layers of protection, including hardware enforcement, are essential to ensure robust safety in medical devices. The following graphic reflects the operation layer of such a solution for an AID system:

<img width="470" height="228" alt="image" src="https://github.com/user-attachments/assets/25def9bd-342e-416b-b16e-1cb61494db70" />

Crucially, (as recently illustrated by the 2026 Tandem Mobi insulin pumps' recall), security measures must contain measures to fail safely rather than completely shutting down upon error detection.

Intrigued by this issue but lacking home access to physical medical pumps or a wet lab, I built a virtual Hardware-in-the-Loop testing setup on my laptop to evaluate whether a standalone microcontroller placed between an AID's control program and actuator can enforce physiologically safe limits in real time, even when the control program is manipulated or compromised.

## Interlock architecture: how the simulation works

The sandbox splits the pump into two separate components which interface through a virtual serial cable (RFC 2217 on port 4000, via pyserial):

1. **patient_simulator.py**
    * Represents the (potentially compromised / "untrustworthy") control code.
    * Sends regular commands along with three distinct cyberattack styles:
      * (1) **run_unsafe_rate():** blatantly unsafe rates bypassing the max insulin command amount,
      * (2) **run_dos_attack():** DoS-type attacks where too many commands are sent within a specific time interval, and
      * (3) **run_low_and_slow():** stealth attacks whose commands are specifically sent to bypass cumulative insulin limits.
    * Updates terminal with test status:
      
      <img width="500" alt="image" src="https://github.com/user-attachments/assets/cfbe0779-46e1-49b2-9e77-e9a601badd19" />

    * Logs decision accuracy & response latency across trials:

      <img width="500" alt="image" src="https://github.com/user-attachments/assets/38805cbf-5923-4e8e-8a46-f451946da07c" />

2. **main.cpp** on Wokwi Arduino Uno:
    * Compiled AVR C++ firmware running on an emulated ATmega328P microcontroller (as configured & seen in diagram.json, wokwi.toml).
    * The following images show (a) what the Wokwi simulator looks like, and (b) graphical logic representation:

      <img width="500" alt="image" src="https://github.com/user-attachments/assets/595519dd-c6e4-4ff6-af14-81dfe624e587" />
      <img width="500" alt="image" src="https://github.com/user-attachments/assets/900f6e19-e3b5-491d-ba11-6279f6e72c70" />

    * Before turning on the actuator relay (simulated by built-in LED Pin 13), the Arduino's firmware checks every incoming command against three pre-evaluated, hardwired safety limits:
      * (1) _Max Single Bolus_ (U_MAX, currently set to 5.0 U): this variable limits large/unsafe single-command spikes caused by data manipulation.
      * (2) _Rolling Hourly Volume_ (R_MAX_HOURLY, currently set to 10.0 U): this variable sets a boundary for safe cumulative insulin within a (scaled) 60-second window to prevent stealth attacks tailored to the system (as explained in run_low_and_slow()).
      * (3) _Minimum Cooldown Time_ (T_MIN = 3000 ms): this variable enables detection of back-to-back command floods sent faster than the safe interval.
    * The main controller logic is intentionally simple & deterministic: _If a command passes all three checks, the Arduino turns Pin 13 HIGH (representing actuation of the commanded insulin dose) and replies ALLOW. If it fails any check, it cuts Pin 13 LOW and replies BLOCK. (representing a pause in actuation & signalling to a healthcare provider)_

Other files contained in this repository include:
Wokwi virtual hardware layout and firmware configuration
   
## Initial results
I tested the interlock across 20 isolated trials covering normal baseline dosing, acute overdoses (5.1 U – 50.0 U), rapid DoS floods (0.1 s intervals), and cumulative stealth creep (2.5 U repeated doses):
- 100.0% classification accuracy (20/20 safe commands passed and unsafe commands blocked)
- 44.0 ms mean end-to-end serial latency (Median: 48.2 ms, Range: 29.6 ms-65.7 ms)
- 75.0% sub-50-ms latency compliance (15/20 trials finished under 50 ms, with minor tail jitter coming from the local TCP/RFC 2217 virtual serial bridge rather than the microcontroller itself)

View the full results in [interlock-experiment-results.csv](interlock-experiment-results.csv)!

## How to reproduce it locally

Enter the following commands in a VSCode terminal:
git clone https://github.com/secret-sahana-mango/aid_interlock_project.git
cd aid_interlock_project
pip install pyserial

Then, open the project in a VSCode window with the Wokwi simulation extension enabled. Press **Play** to start the Arduino Uno and open port 4000.

Next, enter the following command that runs the test script:
python patient_simulator.py


## Regulatory & threat modeling context (in-school Independent Study)

Alongside building the simulation, I studied how medical device cybersecurity frameworks translate into concrete firmware requirements as part of my high school Independent Study:

https://github.com/user-attachments/assets/a39ca45c-a928-402f-9eff-fe90841175c5

Through investigating the FDA Section 524B & Premarket Guidance, I was able to evaluate how connected Automated Insulin Delivery systems qualify as "cyber devices" and what design aspects they are thus mandated to have -- in particular, hardware-enforced Code, Data, & Execution Integrity, which specifically ensures that dosage commands remain within safe physiological boundaries.

In addition, through reading through guidance for STRIDE Threat Modeling & Lifecycle Standards, I practiced mapping spoofing, tampering, and denial-of-service (among other) attack vectors across the CGM-to-controller-to-pump trust boundaries (referencing IEC 62304, ISO 14971, and the FDA's 2026 Quality Management System Regulation).


## Current directions & modifications

To make my project more relevant and reduce some of its current limitations, I have been working on three distinct modifications to it: 

#### 1. Implementing physiologically verified parameters & simulations to control loop
I've been working on connecting the Wokwi serial loop to simglucose (which represents an FDA-approved UVA/Padova Type 1 Diabetes simulator) in order to measure actual blood glucose outcomes (Time in Range, severe hypoglycemia < 54 mg/dL) across pediatric, adolescent, and adult virtual cohorts.

#### 1.5 Interactive vulnerability mapper (semester 2 IS project)
Integrating the Wokwi serial loop with simglucose (UVA/Padova 30-patient simulator) for construction of an interactive tool to visualize how different cyberattacks and regulatory-aligned safeguards alter blood glucose trajectories across different patients.

#### 2. Making interlock variables patient-adaptive
Based on more recent (2026) literature, hardware solutions implementing static thresholds may not be useful to those of different ages with different body-weight-scaled limits; therefore, I am working on tailoring main.cpp's boundaries to reflect these proportions as well as test an exponential Insulin-on-Board (IOB) ring buffer, comparing this with a rigid state machine.

#### 3. Testing on a physical circuit
Acknowledging limitations posed by simulating hardware as opposed to physically building it and recording latency, I want to move from Wokwi simulations onto a physical Arduino Uno + relay circuit to measure pure on-chip micros() evaluation latency. _(Although what would truly be ideal for the development of this project is an actual hardware testbed including a real insulin delivery system to test this with)_
