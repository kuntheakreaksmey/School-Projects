import javax.swing.*;
import java.awt.*;
import java.awt.event.*;

public class Frame extends JFrame {
    private JLabel label;
    private JButton startButton;
    private JTextArea textArea;
    private JScrollPane scrollPane;
    private PlayGame game;

    public Frame() {
        super("Typing Game");
        setSize(1000, 700);
        setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        setLayout(new BorderLayout());

        // Center the frame on the screen
        Dimension screenSize = Toolkit.getDefaultToolkit().getScreenSize();
        int screenWidth = screenSize.width;
        int screenHeight = screenSize.height;
        setLocation((screenWidth - getWidth()) / 2, (screenHeight - getHeight()) / 2);

        label = new JLabel("Welcome to Typing Test");
        label.setHorizontalAlignment(JLabel.CENTER);
        label.setFont(new Font("Arial", Font.BOLD, 50));
        label.setBackground(Color.DARK_GRAY);
        label.setForeground(Color.YELLOW);
        label.setOpaque(true); // Ensure background color is visible
        add(label, BorderLayout.NORTH);

        startButton = new JButton("Start");
        startButton.setHorizontalAlignment(JLabel.CENTER);
        startButton.setFont(new Font("Arial", Font.BOLD, 40));
        startButton.setBackground(Color.DARK_GRAY);
        startButton.setForeground(Color.WHITE);
        startButton.addActionListener(new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                startGame();
            }
        });
        add(startButton, BorderLayout.SOUTH);

        textArea = new JTextArea();
        textArea.setEditable(false);
        textArea.setLineWrap(true);
        textArea.setWrapStyleWord(true);
        textArea.setFont(new Font("Arial", Font.PLAIN, 40));
        textArea.setBackground(Color.BLACK); // Change text background color to black
        scrollPane = new JScrollPane(textArea);
        add(scrollPane, BorderLayout.CENTER);

        game = new PlayGame();
    }

    private void startGame() {
        label.setText("Game started. Type the following sentence as fast as you can:");
        String gameText = text.Original(1);
        textArea.setText(gameText);
        textArea.setForeground(Color.cyan);

        UIManager.put("OptionPane.messageFont", new Font("Arial", Font.PLAIN, 25));
        UIManager.put("OptionPane.buttonFont", new Font("Arial", Font.PLAIN, 25));
        UIManager.put("OptionPane.messageForeground", Color.WHITE);
        UIManager.put("OptionPane.background", Color.DARK_GRAY);
        UIManager.put("Panel.background", Color.DARK_GRAY);

        JOptionPane.showMessageDialog(this, "Press OK when you're ready to start typing.", "Ready?", JOptionPane.INFORMATION_MESSAGE);


        long startTime = System.currentTimeMillis();


        JTextArea textArea = new JTextArea(5, 30);
        textArea.setFont(new Font("Arial", Font.PLAIN, 30));
        textArea.setBackground(Color.GRAY);
        textArea.setForeground(Color.WHITE);
        JScrollPane scrollPane = new JScrollPane(textArea);
        int result = JOptionPane.showConfirmDialog(this, scrollPane, "Start typing:", JOptionPane.OK_CANCEL_OPTION);

        if (result == JOptionPane.OK_OPTION) {
            long endTime = System.currentTimeMillis();
            long elapsedTime = endTime - startTime;
            double seconds = elapsedTime / 1000.0;

            String userTyped = textArea.getText();
            int correctChars = Calculation.countCorrectChars(gameText, userTyped);
            int totalChars = gameText.length();
            int wrongsChars = totalChars - correctChars;
            double accuracy = ((double) correctChars / totalChars) * 100;
            double speed = (totalChars / 5.0) / (seconds / 60.0);

            JOptionPane.showMessageDialog(this, "Time taken: " + seconds + " seconds\n" +
                    "Accuracy: " + String.format("%.2f", accuracy) + "%\n" +
                    "Speed: " + String.format("%.2f", speed) + " words per minute\n" +
                    "Wrong characters: " + wrongsChars);
        }
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(new Runnable() {
            public void run() {
                Frame frame = new Frame();
                frame.setVisible(true);
            }
        });
    }
}