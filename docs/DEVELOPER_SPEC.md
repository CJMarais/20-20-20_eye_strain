# Developer Specification

## Core Principles
- Single-threaded
- Event-driven (`after`)
- No blocking calls

## Timer Logic
- Work → Break → Work
- Controlled via `_tick()`

## Critical Rules
- Only one timer loop active
- No `sleep()`
- UI must run on main thread

## Key Functions
- _tick()
- _advance_to_next_phase()
- _refresh_display()

## Storage
%LOCALAPPDATA%\202020EyeStrain\settings.json