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
        print(f"{CYAN}Time taken: {PURPLE}{
             (end_time - start_time).total_seconds():.2f} seconds{RESET}")
        for key, value in final_stats.items():
            print(f"{CYAN}{key.capitalize()}: {PURPLE}{value}{RESET}")
        print("-"*20)

        save_model(board, agent)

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
