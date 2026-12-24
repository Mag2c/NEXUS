def print_board(board):
    """Отображает игровое поле."""
    for row in board:
        print(" | ".join(row))
        print("-" * 9)


def check_winner(board, player):
    """Проверяет, выиграл ли игрок."""
    # Проверка строк
    for row in board:
        if all(cell == player for cell in row):
            return True
    # Проверка столбцов
    for col in range(3):
        if all(board[row][col] == player for row in range(3)):
            return True
    # Проверка диагоналей
    if all(board[i][i] == player for i in range(3)) or all(board[i][2-i] == player for i in range(3)):
        return True
    return False


def is_board_full(board):
    """Проверяет, заполнено ли поле."""
    return all(cell != " " for row in board for cell in row)


def play_game():
    """Основная функция игры."""
    board = [[" " for _ in range(3)] for _ in range(3)]
    current_player = "X"
    game_over = False

    print("Игра 'Крестики-нолики'!")
    print("Введите координаты хода (строка и столбец, например 1 2).")
    print("Играют игроки X и O.")

    while not game_over:
        print_board(board)
        move = input(f"Ход игрока {current_player} (строка и столбец, например 1 2): ").strip()

        try:
            row, col = map(int, move.split())
            row -= 1
            col -= 1

            if not (0 <= row < 3 and 0 <= col < 3):
                print("Ошибка: координаты вне диапазона (1-3)!")
                continue

            if board[row][col] != " ":
                print("Ошибка: клетка уже занята!")
                continue

            board[row][col] = current_player

            if check_winner(board, current_player):
                print_board(board)
                print(f"Игрок {current_player} выиграл! 🎉")
                game_over = True
            elif is_board_full(board):
                print_board(board)
                print("Ничья! 🤝")
                game_over = True
            else:
                current_player = "O" if current_player == "X" else "X"

        except (ValueError, IndexError):
            print("Ошибка: введите два числа (строка и столбец) от 1 до 3!")


# Запуск игры
if __name__ == "__main__":
    play_game()