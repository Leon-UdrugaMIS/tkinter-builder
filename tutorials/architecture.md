# Tkinter Studio Architecture

## Designer

The designer creates and edits project models. It must not execute arbitrary
backend code or directly send hardware output.

Designer responsibilities:

- Component palette
- Canvas selection and movement
- Properties inspector
- Screen hierarchy
- Event assignments
- Binding assignments
- Undo/redo
- Project save/load
- Runtime preview
- Export

## Project model

A `.tksp` project is a JSON model containing:

- Project name and dimensions
- Component definitions
- Screens
- Tags
- Bindings
- Events
- Alarms
- Workflows
- Layout profiles

The project model is data. Python backend code is loaded only by the runtime
through registered, validated modules.

## Runtime engine

The runtime coordinates:

- Tag database
- I/O connections
- Alarm engine
- Output engine
- Workflows and state machines
- Component bindings
- Station sessions
- Logging and diagnostics

## Tag Database

The Tag Database is the authoritative source for named runtime data. Tags carry:

- Unique ID
- Display name
- Data type
- Unit
- Range
- Access mode
- Source
- Quality
- Timestamp
- Enabled/archived state

Component properties may read tags, but they must not define competing tag
systems.

## I/O engine

Protocol adapters isolate communication details. Components and workflows send
external changes through the Output Engine, not by publishing raw payloads.

## Alarm engine

The Alarm Engine owns alarm state and lifecycle. The annunciator reflects engine
state and must not maintain an unrelated alarm truth.

## Output engine

The Output Engine performs:

- Permission validation
- Station validation
- Operating-mode validation
- Command configuration validation
- Interlock evaluation
- Confirmation
- Transport availability
- Feedback verification

## Event bus

The event bus distributes runtime notifications such as:

- Runtime started/stopped
- Alarm changed
- Output executed
- Diagnostics changed
- Connection lost/restored
- Workflow executed

Subscribers must not bypass the output permission system.

## Lifecycle

```text
Load project
Validate schema
Initialize logging
Initialize security
Initialize tags
Initialize I/O
Initialize alarms
Initialize outputs
Initialize workflows
Initialize components
Initialize stations
Show login
Running
Shutdown
```

Shutdown reverses the dependency order and closes event, output and I/O services
before database and station cleanup.
