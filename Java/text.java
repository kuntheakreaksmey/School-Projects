import java.util.Random;

public class text {
    static Random random = new Random();
    static String[] ListOfShortText = {
            "The quick brown fox jumps over the lazy dog.",
            "She sells seashells by the seashore.",
            "Peter Piper picked a peck of pickled peppers.",
            "How much wood would a woodchuck chuck if a woodchuck could chuck wood?",
            "I scream, you scream, we all scream for ice cream.",
            "To be or not to be, that is the question.",
            "A penny saved is a penny earned.",
            "Life is like a box of chocolates, you never know what you're gonna get.",
            "Where there's a will, there's a way.",
            "You can't judge a book by its cover.",
            "Beauty is in the eye of the beholder.",
            "The cat jumped over the fence while the dog barked loudly.",
            "A storm is brewing in the distance, with dark clouds gathering overhead.",
            "She sang a beautiful melody, her voice echoing through the empty hall.",
            "The old man walked slowly down the street, leaning on his cane for support.",
            "The sun set behind the mountains, painting the sky in hues of orange and pink.",
            "Children played games in the park, their laughter filling the air with joy",
            "The flowers bloomed brightly in the garden, filling it with color and fragrance.",
            "Waves crashed against the shore, their rhythmic sounds soothing to the soul.",
            "She danced gracefully across the stage, captivating the audience with her moves."
    };
    static String[] ListOfLongText = {
            "As the sun began to set, casting a warm glow over the horizon, the children gathered around the old oak tree in the center of the park, their laughter echoing through the air as they played games and chased after each other.",
            "With a gentle breeze blowing through the open windows, the sound of birds singing in the distance, and the sweet scent of wildflowers wafting through the air, she sat at her desk, pen in hand, ready to write the next chapter of her novel.",
            "When he laughs at all my jokes and he says I'm so American. Oh God, it's just not fair of him to make me feel this much. I’ll go anywhere he goes and he says I'm so American, Oh God, I'm gonna marry him if he keeps this shit up.",
            "In the heart of the bustling city, amidst the hustle and bustle of everyday life, a lone street performer stood on the corner, his guitar in hand, strumming a haunting melody that seemed to capture the essence of the urban landscape.",
            "As the snow began to fall softly from the sky, blanketing the world in a layer of white, she stepped outside into the winter wonderland, her breath forming clouds in the cold air as she made her way through the quiet streets, marveling at the beauty of the season.",
            "With the sun shining brightly overhead and the sound of waves crashing against the shore in the distance, they walked hand in hand along the sandy beach, the warmth of each other's touch filling them with a sense of peace and contentment.",
            "As the first drops of rain began to fall from the sky, she hurriedly gathered her belongings and ran for cover, seeking shelter under the awning of a nearby storefront, her heart racing with the thrill of the unexpected downpour.",
            "In the dimly lit cafe, the aroma of freshly brewed coffee mingled with the scent of pastries baking in the oven as patrons sat at tables, lost in conversation or lost in thought, their faces illuminated by the soft glow of candlelight flickering on the walls.",
            "With a backpack slung over his shoulder and a map in hand, he set out on an adventure, eager to explore the unknown and discover hidden treasures in far-off lands, his spirit filled with excitement and anticipation.",
            "I walked through the door with you, the air was cold but something bout it felt like home somehow and I left my scarf there at your sister's house and you've still got it in your drawer, even now",
            "Well, maybe we got lost in translation, maybe I asked for too much but maybe this thing was a masterpiece 'til you tore it all up, runnin scared, I was there I remember it all too well",
            "I want you to know, I'm a mirrorball. I'll show you every version of yourself tonight. I'll get you out on the floor shimmering beautiful and when I break, it's in a million pieces.",
            "I'm so scared of my guitar ‘cause it cuts right through to the heart. Yeah, it knows me too well so I got no excuse I can't lie to it the same way that I lie to you."
    };
    public static String Original(int choice){
        String Original = null;
        if (choice == 1) {
            Original = ListOfShortText[random.nextInt(ListOfShortText.length)];
        } else if (choice == 2) {
            Original = ListOfLongText[random.nextInt(ListOfLongText.length)];
        }
        return Original;
    }
}

