# learn2slither

A snake that learns how to behave in an environment through trial and error.

The program let's you run in in three different modes:

- Human playable. So you can play a game of snake yourself.
- AI training. The snake will learn how to play the game by itself.
- AI inference. The snake will play the game by itself using a pre-trained model.

<img width="1012" height="1040" alt="Screenshot 2026-12-12 at 13 34 11" src="https://github.com/user-attachments/assets/3bdd72d4-eedc-46e5-8c95-def96b68bff8" />

## Keybindings

You can use the following keys in the graphical interface to control the snake or the game:

| Keyboard                | Action                              |
| ----------------------- | ----------------------------------- |
| `↑`                     | Move up                             |
| `←`                     | Move left                           |
| `↓`                     | Move down                           |
| `→`                     | Move right                          |
| `Space`                 | Toggle game movement (Pause/Resume) |
| `d`                     | Step by step, one turn              |
| `1`, `2`, `3`, `4`, `5` | Set game speed (default: 1)         |
| `Esc`                   | Exit the game                       |

# Program

## Initial setup

```bash
git clone https://github.com/magnitopic/learn2slither.git
cd learn2slither
make
source .venv/bin/activate
```

## Usage

You can configure the functionality of the program via command line arguments or by editing the `snake.yml` configuration file.

```bash
python src/main.py <options>
```

| Argument           | Description                                     |
| ------------------ | ----------------------------------------------- |
| `-h`               | Show help message                               |
| `-sessions`        | Number of sessions to run (default: 100)        |
| `-save <path>`     | Path to save the model                          |
| `-load <path>`     | Path to load the model                          |
| `-dontlearn`       | Disable learning (default: False)               |
| `-visual <on/off>` | Enable visual output (default: True)            |
| `-stepbystep`      | Enable step-by-step mode (default: False)       |
| `-config <path>`   | Path to configuration file (default: snake.yml) |

## Examples

### Training example

```bash
python src/main.py -sessions 100 -save models/m.pth -visual off
```

### Inference examples

```bash
python src/main.py -load models/best.pth -dontlearn -visual off
```

## Saved models

| Model                     | Max Length | Nº of Training Sessions |
| ------------------------- | ---------- | ----------------------- |
| `models/best.pth`         | ~47        | 100.000                 |
| `models/training_1.pth`   | ~4         | 1                       |
| `models/training_10.pth`  | ~7         | 10                      |
| `models/training_100.pth` | ~37        | 100                     |
