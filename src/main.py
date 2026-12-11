from core.program_arguments import loadProgramConfig
from aux.colours import YELLOW, RED, CYAN, RESET, PURPLE
from aux.enums import GameMode
from datetime import datetime
import sys


def save_model(board, agent):
    # Only a training run changes the model, so only then there is
    # something to save
    path = board.argsConfig["save"]
    if path and board.game_mode == GameMode.AI_TRAIN:
        agent.save(path)


def show_end_screen(board, screen, stats, seconds):
    """ The results of the run, in the window (same as the terminal) """
    subtitle = {GameMode.HUMAN: "Human player",
                GameMode.AI_TRAIN: "AI training",
                GameMode.AI_TEST: "AI evaluation"}[board.game_mode]
    goal = board.snake.goal_length
    lines = [
        f"Sessions: {stats['episodes']}",
        f"Max length: {stats['best_length']}",
        f"Max duration: {stats['max_duration']}",
        f"Avg length: {stats['avg_length']}",
        f"Avg steps: {stats['avg_steps']}",
        f"Total steps: {stats['total_steps']}",
        f"Time taken: {seconds:.2f} s",
        f"Goal ({goal}): "
        + ("reached" if stats["best_length"] >= goal else "missed"),
    ]
    screen.run_end_screen(subtitle, lines)


def main_loop(board, screen, trainer, agent):
    try:
        # With the lobby, the game mode is chosen before playing
        if board.show_lobby and not screen.run_lobby(board):
            return

        # Run training
        start_time = datetime.now()
        final_stats = trainer.train(board, agent)
        end_time = datetime.now()

        # print stats
        seconds = (end_time - start_time).total_seconds()
        print(f"{CYAN}Time taken: {PURPLE}{seconds:.2f} seconds{RESET}")
        for key, value in final_stats.items():
            print(f"{CYAN}{key.capitalize()}: {PURPLE}{value}{RESET}")
        print("-"*20)

        save_model(board, agent)

        if screen and not screen.window_closed:
            show_end_screen(board, screen, final_stats, seconds)

    except KeyboardInterrupt:
        print(f"{YELLOW}Game interrupted by user{RESET}")
        save_model(board, agent)
        sys.exit(4)
    except Exception as e:
        print(f"{RED}An error occurred: {e}{RESET}")
        sys.exit(5)
    finally:
        if screen:
            screen.close()


if __name__ == "__main__":

    board, screen, trainer, agent = loadProgramConfig()

    main_loop(board, screen, trainer, agent)

    print(f"{CYAN}✌️ Game finished{RESET}")
