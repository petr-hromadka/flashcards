import datetime

# Declaring constants
DEFAULT_EF = 2.5
MIN_EF = 1.3

class Cards:
    """
    Represents a single flashcard with Spaced Repetition (SM-2) metadata.
    """
    next_id = 1

    def __init__(self, term, pronunc, definition, sentence = '', interval=0, ef=DEFAULT_EF, rep=0, 
                 next_review=None, first = None, second = None, third = None,
                 first_time = None, second_time = None, third_time = None):
        
        self.id = Cards.next_id
        Cards.next_id += 1
        self.term = term
        self.pronunc = pronunc
        self.definition = definition
        self.sentence = sentence

        # SM-2 attributes
        self.interval = interval
        self.ef = ef
        self.rep = rep
        
        # If no date is provided (new card), set it to today
        if next_review is None:
            self.next_review = datetime.date.today()
        else:
            self.next_review = next_review

        # Variables for logistics regression
        self.first = first
        self.second = second
        self.third = third
        self.first_time = first_time
        self.second_time = second_time
        self.third_time = third_time


    def update_schedule(self, grade):
        """
        Applies SM-2 logic to update the card's interval, EF, and next review date.
        grade: 0 to 5 (mapped from your ['c', 'v', 'b', 'n', 'm'] keys)
        """
        # If the user passed (grade 3, 4, or 5)
        if grade >= 3:
            if self.rep == 0:
                self.interval = 1
            elif self.rep == 1:
                self.interval = 6
            else:
                self.interval = round(self.interval * self.ef)
            
            self.rep += 1
        else:
            # If the user failed (grade 0, 1, or 2)
            self.rep = 0
            self.interval = 1

        # Calculate new Easiness Factor (EF)
        self.ef = self.ef + (0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02))
        
        # Ensure EF does not drop below the minimum threshold
        if self.ef < MIN_EF:
            self.ef = MIN_EF

        # Update the next review date based on the new interval
        self.next_review = datetime.date.today() + datetime.timedelta(days=self.interval)

    def __str__(self):
        return (f"Term: {self.term}\n"
                f"Pronunciation: {self.pronunc}\n"
                f"Definition: {self.definition}\n"
                f"Next Review: {self.next_review}")