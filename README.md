<img width="2504" height="1242" alt="Screenshot 2026-06-19 at 5 05 43 PM" src="https://github.com/user-attachments/assets/4e2d28d8-e0c1-447a-9fe4-2357446a8790" />

## Idea of the project

![SpaghettiExample](https://github.com/user-attachments/assets/56b2ee48-3078-4bb3-a339-dc810db39534)

When using 3D printers, failures are inevitable. One of the most common types of failure occurs when the printed object detaches from the bed, resulting in a mess of stringy filament caused by the printer extruding into mid-air — commonly referred to as **spaghetti**. 

This unexpected behavior can lead to issues such as filament blobs forming on the hotend, potentially causing damage, as well as wasting filament and printing time. 

The goal of this project is to use **machine vision** to detect these failures early and stop the printing process before any serious damage occurs, ultimately saving both **filament** and **time**.

## Verify setup

After installing the system dependencies and configuring your printers, run from the `system` directory.

Check printer and camera connections:

```sh
.venv/bin/python -m verify.verify_setup --printers true
```

Check if notifications are sent:

```sh
.venv/bin/python -m verify.verify_setup --notifications true
```