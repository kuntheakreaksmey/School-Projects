import java.util.Scanner;

public class PlayGame {
    static Scanner scanner = new Scanner(System.in);
    public static void TypingGame (){
        System.out.print("ENTER to START");
        scanner.nextLine();
        System.out.println("-------------------------------------");
        System.out.print("Type [1] for Short text and [2] for longer one:  ");
        int choice = scanner.nextInt();
        String OriginalText = text.Original(choice);
        scanner.nextLine();
        System.out.println("-------------------------------------");
        System.out.println("Type the following sentence as fast as you can:");
        System.out.println(OriginalText);

        System.out.print("\nPress ENTER when you're ready to start typing...");
        scanner.nextLine();

        long startTime = System.currentTimeMillis();

        System.out.println("Start typing:");
        String userTyped = scanner.nextLine();

        long endTime = System.currentTimeMillis();
        long elapsedTime = endTime - startTime;
        double seconds = elapsedTime / 1000.0;

        int correctChars = Calculation.countCorrectChars(OriginalText, userTyped);
        int totalChars = OriginalText.length();
        int wrongsChars = totalChars - correctChars;
        double accuracy = ((double) correctChars / totalChars) * 100;
        double speed = (totalChars / 5.0) / (seconds / 60.0);

        System.out.println("\n-------------------------------------");
        System.out.println("RESULT");
        System.out.println("Time taken: " + seconds + " seconds");
        System.out.printf("Accuracy: %.2f %%\n", accuracy);
        System.out.printf("Speed: %.2f words per minutes\n", speed);
        if (wrongsChars != 0) System.out.println("Wrong characters: " + wrongsChars);
        System.out.println("-------------------------------------");
    }
}
