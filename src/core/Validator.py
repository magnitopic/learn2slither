import os
import re
import sys

from agent.Model import ACTIVATIONS

# Fixed by the code: size of Board.get_state() and number of relative actions
STATE_SIZE = 16
ACTION_COUNT = 3

OPTIMIZERS = ("adam", "rmsprop", "sgd")
WEIGHT_INITS = ("xavier_uniform", "kaiming_uniform")

# Screen limits, in pixels (see the drawing positions in Screen)
MIN_SCREEN_PX = 200
MIN_SCREEN_PX_END = 500  # lobby and end screen
MIN_SCREEN_PX_STATS = 720
MIN_CELL_PX = 10

SECTIONS = (
    "args", "game.screen", "game.screen.colour", "game.snake", "game.board",
    "ai.training", "ai.model", "ai.agent", "ai.rewards",
)

NUMBER = (int, float)


class Validator:
    def __init__(self):
        self.errors = []

    def add_error(self, message):
        self.errors.append(message)

    def check(self, path, value, types, *, nullable=False, minimum=None,
              maximum=None, above=None, below=None, choices=None):
        """
        Checks one value and appends a message to `errors` for every rule it
        breaks (nothing is raised, so all the problems are shown at once).
        `path` is the name shown in the message, like "args.sessions".
        """
        types = types if isinstance(types, tuple) else (types,)
        if value is None:
            if not nullable:
                self.errors.append(f"{path} is required.")
            return

        # bool is a subclass of int in Python: true must not pass as a number
        if isinstance(value, bool) and bool not in types:
            self.errors.append(
                f"{path} must be {self._names(types)}, got a boolean.")
            return
        if not isinstance(value, types):
            self.errors.append(f"{path} must be {self._names(types)}, "
                               f"got {type(value).__name__} ({value!r}).")
            return

        if choices is not None and value not in choices:
            self.errors.append(f"{path} must be one of {list(choices)}, "
                               f"got {value!r}.")
        if minimum is not None and value < minimum:
            self.errors.append(
                f"{path} must be at least {minimum}, got {value}.")
        if maximum is not None and value > maximum:
            self.errors.append(
                f"{path} must be at most {maximum}, got {value}.")
        if above is not None and value <= above:
            self.errors.append(
                f"{path} must be greater than {above}, got {value}.")
        if below is not None and value >= below:
            self.errors.append(
                f"{path} must be less than {below}, got {value}.")

    def check_colour(self, path, value):
        """ A colour is [r, g, b] or "#RRGGBB" """
        if isinstance(value, str):
            if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                return
        elif isinstance(value, list) and len(value) == 3:
            if all(type(c) is int and 0 <= c <= 255 for c in value):
                return
        self.errors.append(
            f'{path} must be [r, g, b] (0-255) or "#RRGGBB", got {value!r}.')

    def _names(self, types):
        return " or ".join(t.__name__ for t in types)

    """ -- One method per section: types and ranges of each key -- """

    def validate_args(self, args):
        self.check("args.sessions", args.get("sessions"), int,
                   nullable=True, minimum=1)
        self.check("args.save", args.get("save"), str, nullable=True)
        self.check("args.load", args.get("load"), str, nullable=True)
        self.check("args.config", args.get("config"), str)
        self.check("args.visual", args.get("visual"), str,
                   choices=("on", "off"))
        self.check("args.dontlearn", args.get("dontlearn"), bool)
        self.check("args.stepbystep", args.get("stepbystep"), bool)
        self.check("args.showlobby", args.get("showlobby"), bool)

        # Rules that need the filesystem
        load = args.get("load")
        if isinstance(load, str) and not os.path.isfile(load):
            self.errors.append(f"args.load: file '{load}' does not exist.")
        save = args.get("save")
        if isinstance(save, str) and os.path.isdir(save):
            self.errors.append(f"args.save: '{save}' is a directory, "
                               "give a file path.")

    def validate_game(self, game):
        screen = game["screen"]
        self.check("game.screen.size_px", screen.get("size_px"), int,
                   minimum=MIN_SCREEN_PX)
        self.check("game.screen.show_stats", screen.get("show_stats"), bool)
        self.check("game.screen.show_grid", screen.get("show_grid"), bool)
        for key in ("snake", "apple_green", "apple_red", "button", "bg"):
            self.check_colour(f"game.screen.colour.{key}",
                              screen["colour"].get(key))

        snake = game["snake"]
        if "initial_length" in snake:
            self.check("game.snake.initial_length", snake["initial_length"],
                       int, minimum=1)
        if "show_vision" in snake:
            self.check("game.snake.show_vision", snake["show_vision"], bool)
        if "goal_length" in snake:
            self.check("game.snake.goal_length", snake["goal_length"], int,
                       minimum=1)

        board = game["board"]
        self.check("game.board.size", board.get("size"), int, minimum=4)
        if "step_by_step" in board:
            self.check("game.board.step_by_step", board["step_by_step"], bool)
        self.check("game.board.num_green_apples",
                   board.get("num_green_apples"), int, minimum=1)
        self.check("game.board.num_red_apples",
                   board.get("num_red_apples"), int, minimum=0)

    def validate_ai(self, ai):
        training = ai["training"]
        self.check("ai.training.sessions", training.get("sessions"), int,
                   minimum=1)
        self.check("ai.training.max_steps", training.get("max_steps"), int,
                   minimum=1)

        self.validate_model(ai["model"])
        self.validate_agent(ai["agent"])
        self.validate_rewards(ai["rewards"])

    def validate_model(self, model):
        self.check("ai.model.input_size", model.get("input_size"), int,
                   choices=(STATE_SIZE,))
        self.check("ai.model.output_size", model.get("output_size"), int,
                   choices=(ACTION_COUNT,))

        sizes = model.get("hidden_sizes")
        self.check("ai.model.hidden_sizes", sizes, list)
        if isinstance(sizes, list):
            if not sizes:
                self.errors.append(
                    "ai.model.hidden_sizes needs at least one layer.")
            for i, size in enumerate(sizes):
                self.check(f"ai.model.hidden_sizes[{i}]", size, int,
                           minimum=1)

        if "activation" in model:
            self.check("ai.model.activation", model["activation"], str,
                       choices=tuple(ACTIVATIONS))
        if "weight_init" in model:
            self.check("ai.model.weight_init", model["weight_init"], str,
                       choices=WEIGHT_INITS)

    def validate_agent(self, agent):
        def check(key, types, **rules):
            self.check(f"ai.agent.{key}", agent.get(key), types, **rules)

        check("learning_rate", NUMBER, above=0, maximum=1)
        check("gamma", NUMBER, minimum=0, maximum=1)
        check("epsilon_start", NUMBER, minimum=0, maximum=1)
        check("epsilon_end", NUMBER, minimum=0, maximum=1)
        check("batch_size", int, minimum=1)
        check("memory_size", int, minimum=1)
        check("target_update_frequency", int, minimum=1)

        # Either the word "auto" or a factor applied after every session
        if agent.get("epsilon_decay") != "auto":
            check("epsilon_decay", NUMBER, above=0, maximum=1)

        # The agent accepts any capitalisation of the optimizer
        optimizer = agent.get("optimizer")
        if isinstance(optimizer, str):
            optimizer = optimizer.lower()
        self.check("ai.agent.optimizer", optimizer, str, choices=OPTIMIZERS)

        # Optional keys
        if "epsilon_decay_fraction" in agent:
            check("epsilon_decay_fraction", NUMBER, above=0, maximum=1)
        if "gradient_clip" in agent:
            check("gradient_clip", NUMBER, minimum=0)
        if "use_double_dqn" in agent:
            check("use_double_dqn", bool)

    def validate_rewards(self, rewards):
        def check(key, types=NUMBER, **rules):
            self.check(f"ai.rewards.{key}", rewards.get(key), types, **rules)

        # The signs asked by the subject
        check("green_apple", above=0)
        check("red_apple", below=0)
        check("death", below=0)
        check("step", maximum=0)

        if "use_distance_rewards" in rewards:
            check("use_distance_rewards", bool)
        # Only needed (and only used) with the distance rewards on
        if rewards.get("use_distance_rewards") is True:
            check("closer_to_apple", minimum=0)
            check("farther_from_apple", maximum=0)

    """ -- Values that are valid alone but conflict with each other -- """

    def validate_conflicts(self, configs):
        """ Only called when every single value is valid """
        self.args_conflicts(configs["args"])
        self.board_conflicts(configs["game"])
        self.screen_conflicts(configs["args"], configs["game"])
        self.ai_conflicts(configs["ai"])

    def args_conflicts(self, args):
        visual = args["visual"] == "on"

        if args["dontlearn"]:
            if args["load"] is None:
                self.add_error(
                    "args.dontlearn needs a model: set args.load.")
            if args["save"] is not None:
                self.add_error("args.save has no effect with args.dontlearn: "
                               "nothing is learned, so nothing is saved.")
        elif not visual and args["save"] is None:
            self.add_error("Training with args.visual 'off' and no args.save "
                           "would discard the result.")

        if args["stepbystep"] and not visual:
            self.add_error("args.stepbystep needs args.visual to be 'on'.")
        if args["showlobby"] and not visual:
            self.add_error("args.showlobby needs args.visual to be 'on'.")

    def board_conflicts(self, game):
        size = game["board"]["size"]
        length = game["snake"].get("initial_length", 3)
        apples = (game["board"]["num_green_apples"]
                  + game["board"]["num_red_apples"])

        # The snake is placed in a straight line, with one free cell ahead
        if length > size - 1:
            self.add_error(
                f"game.snake.initial_length ({length}) does not fit in a "
                f"board of size {size}: the maximum is {size - 1}.")
        free_cells = size * size - length
        if apples > free_cells:
            self.add_error(
                f"{apples} apples do not fit: a board of size {size} with a "
                f"snake of length {length} has {free_cells} free cells.")

    def screen_conflicts(self, args, game):
        # Without a window the screen settings are not used
        if args["visual"] == "off":
            if game["board"].get("step_by_step", False):
                self.add_error("game.board.step_by_step needs args.visual "
                               "to be 'on'.")
            return

        screen = game["screen"]
        size_px = screen["size_px"]

        # The end screen is always shown with the display on
        needed, reason = MIN_SCREEN_PX_END, "to show the end screen"
        if screen["show_stats"]:
            needed, reason = MIN_SCREEN_PX_STATS, "with show_stats on"
        if size_px < needed:
            self.add_error(f"game.screen.size_px must be at least {needed} "
                           f"{reason}, got {size_px}.")

        # The board takes 70% of the window (see Screen)
        max_board = int(size_px * 0.7) // MIN_CELL_PX
        if game["board"]["size"] > max_board:
            self.add_error(
                f"game.board.size {game['board']['size']} is too big for a "
                f"window of {size_px}px: the maximum is {max_board}.")

        self.colour_conflicts(screen["colour"])

    def colour_conflicts(self, colour):
        rgb = {name: self._rgb(value) for name, value in colour.items()
               if name in ("snake", "apple_green", "apple_red",
                           "button", "bg")}
        white, black = (255, 255, 255), (0, 0, 0)

        # Everything drawn on the white board must be told apart
        on_board = ("snake", "apple_green", "apple_red")
        for i, first in enumerate(on_board):
            if rgb[first] == white:
                self.add_error(f"game.screen.colour.{first} cannot be white, "
                               "it is the colour of the board.")
            for second in on_board[i + 1:]:
                if rgb[first] == rgb[second]:
                    self.add_error(f"game.screen.colour.{first} and "
                                   f"{second} cannot be the same.")

        # The text is black
        for name in ("button", "bg"):
            if rgb[name] == black:
                self.add_error(f"game.screen.colour.{name} cannot be black, "
                               "it is the colour of the text.")

    def ai_conflicts(self, ai):
        agent = ai["agent"]
        start, end = agent["epsilon_start"], agent["epsilon_end"]

        if end > start:
            self.add_error(f"ai.agent.epsilon_end ({end}) cannot be greater "
                           f"than epsilon_start ({start}).")
        if agent["epsilon_decay"] == "auto" and end == 0 and start > 0:
            self.add_error("ai.agent.epsilon_end must be greater than 0 with "
                           "epsilon_decay 'auto', or exploration would stop "
                           "after the first session.")
        if agent["batch_size"] > agent["memory_size"]:
            self.add_error(
                f"ai.agent.batch_size ({agent['batch_size']}) cannot be "
                f"greater than memory_size ({agent['memory_size']}): the "
                "network would never train.")

        rewards = ai["rewards"]
        if rewards["death"] >= rewards["red_apple"]:
            self.add_error("ai.rewards.death must be lower than red_apple: "
                           "dying is the worst outcome.")
        if rewards.get("use_distance_rewards", False):
            closer = rewards["closer_to_apple"]
            if closer <= rewards["farther_from_apple"]:
                self.add_error("ai.rewards.closer_to_apple must be greater "
                               "than farther_from_apple.")
            if closer >= rewards["green_apple"]:
                self.add_error("ai.rewards.closer_to_apple must be lower than "
                               "green_apple, or approaching pays more than "
                               "eating.")

    """ -- Entry point -- """

    def validate_configs(self, configs):
        """ Raises one ValueError listing every problem found """
        for path in SECTIONS:
            node = configs
            for name in path.split("."):
                node = node.get(name) if isinstance(node, dict) else None
            if not isinstance(node, dict):
                self.add_error(f"Missing section '{path}' in config file.")
        self._raise_errors()

        self.validate_args(configs["args"])
        self.validate_game(configs["game"])
        self.validate_ai(configs["ai"])
        # Comparing values only makes sense once they all have the right type
        self._raise_errors()

        self.validate_conflicts(configs)
        self._raise_errors()

    def _raise_errors(self):
        if self.errors:
            print("\n  - ".join(["Invalid config:"] + self.errors))
            sys.exit(10)

    def _rgb(self, colour):
        if isinstance(colour, str):
            return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
        return tuple(colour)
