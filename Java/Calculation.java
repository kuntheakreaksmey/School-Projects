public class Calculation {
    public static int countCorrectChars(String original, String typed) {
        int count = 0;
        int minLength = Math.min(original.length(), typed.length());
        for (int i = 0; i < minLength; i++) {
            if (original.charAt(i) == typed.charAt(i)) {
                count++;
            }
        }
        return count;
    }
}
