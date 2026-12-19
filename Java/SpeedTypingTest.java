import java.util.Scanner;

public class SpeedTypingTest {
    public static void main(String[] args) {
        Scanner scanner = new Scanner(System.in);

        System.out.println("Welcome to the Speed Typing Test!");

        while (true){
            PlayGame.TypingGame();
            System.out.print("\nWould you like to try again? (Y/N):  ");
            String choice = scanner.nextLine();
            if (!choice.equalsIgnoreCase("Y")) {
                break; // Exit the loop if the user doesn't want to try again
            }
        }
        System.out.println("Thank you");
    }
}
