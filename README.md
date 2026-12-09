# DOT AI AGENT v0.0.1

Independent Android automation agent.
This project is separate from the existing DOT AI project.

## Architecture
- Agent Core: task lifecycle and orchestration
- Planner: converts goals into steps
- Task Manager: persistent task records
- Android Controller: Android integration interfaces
- Accessibility: future user-enabled Accessibility Service bridge
- Resource Monitor: CPU, RAM and thermal monitoring
- Browser Agent: future web research interface
- Security: permission and approval checks
- Execution Engine: tool dispatch
- Self Recovery: checkpoint and recovery interfaces
- X11 UI: separate presentation layer

## Current status
Initial scaffold only. Android actions, browser automation and
graphical X11 dashboard are not implemented yet.

Run:
    python -m dot_agent

The program currently runs in safe planning/demo mode.
