from aux.colours import PURPLE, YELLOW, RESET, CYAN
from aux.enums import GameMode
from tqdm import tqdm
import time


class Trainer:
    def __init__(self, board, gameConfig, screen=None):
        # Global values
        self.sessions = board.argsConfig["sessions"] or gameConfig.get(
            "sessions", 1000)
        self.max_steps = gameConfig['max_steps']
        self.human_game = board.game_mode == GameMode.HUMAN

        # The screen is None when the display is off (-visual off)
        self.screen = screen
        self.step_by_step = board.step_by_step or \
            board.argsConfig["stepbystep"]

        # Session values
        self.episode_steps = 0
        self.episode_losses = []
        self.game_over = False

        # Current training state
        self.current_episode: int = 0
        self.total_steps = 0
        self.total_length = 0
        self.best_length = 0
        self.max_duration = 0
        self.session_max_length = 0
        self.quit = False

    def train(self, board, agent):
        # The game mode can be chosen in the lobby, after the Trainer is built
        self.human_game = board.game_mode == GameMode.HUMAN
        training = board.game_mode == GameMode.AI_TRAIN

        if self.human_game:
            self.sessions = 1
            print(f"{YELLOW}Playing as human{RESET}")
        else:
            # Only the training mode explores and updates the network
            agent.set_learning(training)
            if training:
                agent.plan_epsilon_decay(self.sessions)
                print(f"{YELLOW}Starting training for "
                      f"{self.sessions} sessions ⚙️{RESET}")
            else:
                print(f"{YELLOW}Starting evaluation for "
                      f"{self.sessions} sessions 🧪{RESET}")

        bar = tqdm(total=self.sessions, unit="session", dynamic_ncols=True,
                   desc="Training" if training else "Evaluating",
                   disable=self.screen is not None or self.human_game)

        try:
            for episode in range(self.sessions):
                self.current_episode += 1

                length = self.run_episode(board, agent)
                self.total_length += length

                if training:
                    agent.update_epsilon()

                self.max_duration = max(self.max_duration,
                                        self.episode_steps)
                if length > self.session_max_length:
                    self.session_max_length = length
                    if self.screen:
                        self.screen.update_session_max_length(length)
                if self.screen:
                    self.screen.update_previous_episode_length(length)

                self.update_progress_bar(bar, length, agent, training)

                if self.quit:
                    break
        finally:
            bar.close()

        self.best_length = self.session_max_length
        final_stats = self.get_stats()

        print("-"*20)
        if self.human_game:
            print(f"{YELLOW}-- Game over! --\n"
                  f"{CYAN}Final length: {PURPLE}{self.best_length}{RESET}")
        else:
            print(f"{YELLOW}-- Game over! --\n"
                  f"{CYAN}Max length: {PURPLE}{self.best_length}\n"
                  f"{CYAN}Max duration: {PURPLE}{self.max_duration}{RESET}")

        return final_stats

    def update_progress_bar(self, bar, length, agent, training):
        info = {
            "last": length,
            "avg": f"{self.total_length / self.current_episode:.1f}",
            "max": self.session_max_length,
        }
        if training:
            info["eps"] = f"{agent.epsilon:.3f}"
        bar.set_postfix(info, refresh=False)
        bar.update(1)

    def run_episode(self, board, agent):
        state = board.reset()
        self.episode_steps = 0
        self.episode_losses = []
        self.game_over = False
        length = board.snake.length

        # Display the initial state
        if self.screen:
            self.screen.move = None
            self.screen.render(board, self.get_display_info(board, agent))
            if self.step_by_step:
                print("🚶 Step by step: SPACE = next turn, ESC = quit")
                if self.screen.wait_for_key_step_by_step(board) == 'quit':
                    self.quit = True
                    return length
            else:
                self.screen.clock_tick()

        while not self.game_over:
            if self.screen and not self.step_by_step:
                # Normal mode: quit, pause and speed events
                if not self.screen.handle_events(board):
                    self.quit = True
                    break

                while self.screen.paused and not self.screen.step_requested:
                    time.sleep(0.1)
                    if not self.screen.handle_events(board):
                        self.quit = True
                        return length
                self.screen.step_requested = False

            if board.snake.show_vision and self.screen:
                print(board.snakeVision())
                print("Moving in direction:",
                      board.snake.current_direction.name.lower())
                print("_"*20)

            # Choose the move: the keyboard or the AI
            if self.human_game:
                action = self.screen.move
            else:
                action = agent.select_action(state)

            # Update board state
            next_state, reward, self.game_over = board.handleTurn(action)
            if self.game_over and self.screen and not self.human_game:
                print(f"{YELLOW}-- RESET --{RESET}")
                print("-"*20)

            # Update agent with the new state and reward
            if board.game_mode == GameMode.AI_TRAIN:
                agent.store_experience(
                    state, action, reward, next_state, self.game_over)

            state = next_state

            # Train agent
            if board.game_mode == GameMode.AI_TRAIN:
                loss = agent.train_step()
                if loss is not None:
                    self.episode_losses.append(loss)

            # Update stats
            self.total_steps += 1
            self.episode_steps += 1
            if not self.game_over:
                length = max(length, board.snake.length)

            if self.screen and not self.game_over:
                self.screen.render(board, self.get_display_info(board, agent))

                if self.step_by_step:
                    if self.screen.wait_for_key_step_by_step(board) == 'quit':
                        self.quit = True
                        break
                else:
                    self.screen.clock_tick()

            # Limit of steps to avoid infinite loops
            if self.episode_steps >= self.max_steps:
                break

        return length

    def get_display_info(self, board, agent):
        return {
            'episode': self.current_episode,
            'steps': self.episode_steps,
            'length': board.snake.length,
            'epsilon': getattr(agent, 'epsilon', 0),
            'session_max_length': self.session_max_length,
            'step_by_step': self.step_by_step
        }

    def get_stats(self):
        avg_steps = self.total_steps / \
            self.current_episode if self.current_episode > 0 else 0
        avg_length = self.total_length / \
            self.current_episode if self.current_episode > 0 else 0
        return {
            "episodes": self.current_episode,
            "total_steps": self.total_steps,
            "best_length": self.best_length,
            "avg_length": round(avg_length, 2),
            "avg_steps": avg_steps
        }
