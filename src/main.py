from core.program_arguments import loadProgramConfig
from aux.colours import YELLOW, RED, CYAN, RESET
from datetime import datetime
import sys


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
        print(f"Time taken: {end_time - start_time}")
        print("-"*20)
        print(final_stats)
        print("-"*20)

        # TODO -> save model if training

    except KeyboardInterrupt:
        print(f"{YELLOW}Game interrupted by user{RESET}")
        # TODO -> temp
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
