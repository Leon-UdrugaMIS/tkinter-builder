# Designer Fundamentals

## Create a screen

1. Open Tkinter Studio.
2. Choose **File > New Project**.
3. Use the screen tabs to select or add a screen.
4. Add components from the palette.
5. Save the project with **Ctrl+S**.

## Add and select objects

Use the Components palette to add widgets.
Components can also be selected in the Hierarchy panel.

## Move and edit components

Drag a component to move it. Use Properties to edit:

- Name
- Text
- X and Y position
- Width and height
- Enabled, visible and locked states
- Text and background colors

## Copy and group workflow

- **Ctrl+C** copies the selected component.
- **Ctrl+V** pastes it.
- **Ctrl+D** can be wired to duplicate behavior.
- **Delete** removes the selected component.
- **Ctrl+Z** and **Ctrl+Y** undo and redo changes.

## Work with screens

The project supports multiple named screens. Each screen has its own component
membership. Use the screen tab `+` to add a new screen.

## Canvas controls

- Toggle the grid from **View > Toggle Grid**.
- Use View zoom controls for larger or smaller canvas presentation.
- Open Runtime Preview to validate the layout.

## Properties exercise

1. Add a Gauge.
2. Set text to `Motor Temperature`.
3. Set unit to `°C`.
4. Set width to `220` and height to `194`.
5. Bind `value` to `plant.line1.motor1.temperature`.
6. Preview the screen.

## Save and reopen

`.tksp` projects contain dimensions, components, tags, screens, bindings,
alarms and workflows.

Project dimensions and component properties are stored in `.tksp` JSON projects.
