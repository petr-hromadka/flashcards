# This file serves a flashcard memorisation program

# Importing libraries
from cards import Cards
import pickle
from datetime import date, datetime
import random
from loading_vocab import load_vocabulary, load_vocabulary_json
from regression import regression
import math

# Declaring constants
CHAR_WIDTH =  34
ROW_HEIGHT = 32
GRADES = ['c', 'v', 'b', 'n', 'm']
ACTIONS = ['p', 'x', 'd', 'a']
SESSION_LEN = 5
REAPPEAR_GAP = 15 # How many words to show before seeing a passed word again
SUCCESS_TARGET = 3 # How many successful attemps
# File path to the dictionary file
# add here path to your file you want to study


def save_vocab(vocab, pkl_name, vocab_row):
    """
    Docstring for save_vocab
    
    :param vocab: Description
    :param pkl_name: Description
    :param vocab_row: Description
    """

    with open(pkl_name + '.pkl', "wb") as f_pkl:
        saved_vocab = {"vocab" : vocab, "vocab_row" : vocab_row}
        pickle.dump(saved_vocab, f_pkl)

def str_comma(lst):
    """
    Docstring for str_comma
    
    :param lst: Description
    """

    output = ""
    for idx, el in enumerate(lst):
        if idx != len(lst) -1:
            output = output + str(el) + ','
        else:
            output= output + str(el)
        

    return output

def write_obs(card, numeric_grade, direct, name):
    """
    Docstring for write_csv
    """
    csv_name = "observations_" + name + '.csv'

    if numeric_grade == 4:
        dependent_var = '1'
    else:
        dependent_var = '0'
    
    if isinstance(card.second_time, datetime) and isinstance(card.third_time, datetime):
        delay = card.first_time - card.second_time
        consolidation = card.second_time - card.third_time
    else:
        delay = None
        consolidation = None

    term_direction = 0
    if direct == 'term':
        term_direction = 1

    text = [dependent_var, card.first, card.second, card.third, delay, consolidation, term_direction, card.id]

    try: 
        with open(csv_name, 'x') as csv_file:
            csv_file.write("remembered, first_repetition, second_repetition, third_repetition, delay, consolidatin, direction, card_id\n")
            csv_file.write(str_comma(text) + '\n')

    except (FileExistsError):
        with open(csv_name, 'a') as csv_file:
            csv_file.write(str_comma(text) + '\n')
    


def center(word):
    """
    Docstring for center
    
    :param word: Description
    """
    spaces = (CHAR_WIDTH - len(word)) / 2
    space_bef = round(spaces)

    return space_bef

def multi_lines(words):
    """
    Docstring for multi_lines
    
    :param words: Description
    """

    counter = 0
    lines = []

    for word in words.split(' '):

        # If no line exists yet, create the first one
        if not lines:
            lines.append(word)
            continue

        # Check if word fits in current line
        if len(lines[counter]) + len(word) + 1 < CHAR_WIDTH:
            lines[counter] += ' ' + word
        
        # If it does not fit, start a new line
        else:
            counter += 1
            lines.append(word)

    # Print all lines
    for line in lines:
        print(' ' * center(line) + line)

def empty_rows(n):
    """
    """
    print('\n' * n)


def display(card, pkl_name, alg, granu, direct):
    """
    Docstring for screen
    
    :param card: Description
    """
    empty_rows(2)
    print('#' * CHAR_WIDTH)
    title = "LEARN VOCABULARY: "
    print(title + pkl_name[: CHAR_WIDTH - len(title)] + '\n')
    print('-' * CHAR_WIDTH)

    nb_spaces_mod = CHAR_WIDTH - 6 - len(alg) - 17
    print("Mode: " + alg + ' ' * nb_spaces_mod, "Granularity: " + str(granu))

    print("Direction: " + direct)

    print('_' * CHAR_WIDTH + '\n')

    # Depending on the direction print eihter term or definition
    if direct == 'term':
        multi_lines(card.term)
        multi_lines(card.pronunc)
    else:
        multi_lines(card.definition)
        multi_lines(card.sentence)
    
    print('\n' + '- ' * (CHAR_WIDTH // 2) + '\n')


def reveal(card, direct):
    """
    Docstring for reveal
    
    :param card: Description
    """
    if direct == 'term':
        multi_lines(card.definition)
        multi_lines(card.sentence)
    else:
        multi_lines(card.term)
        multi_lines(card.pronunc)

    print('\n' + '-' * CHAR_WIDTH + '\n')


def calculate_forget_prob(card, coefficients, intercept, direct):
    """
    Uses the LogReg formula: p = 1 / (1 + e^-(z))
    where z = b0 + b1*x1 + b2*x2...
    """

    # [first, second, third, delay_sec, consolidation_sec, direction]
    
    # Calculate time features 
    delay_sec = 0
    cons_sec = 0
    if isinstance(card.second_time, datetime):
        delay_sec = (card.first_time - card.second_time).total_seconds()
    if isinstance(card.third_time, datetime):
        cons_sec = (card.second_time - card.third_time).total_seconds()
    
    
    if direct == 'term':
        term_dir = 1 
    else:
        term_dir = 0
    
    # Check first repetition
    if card.first is not None:
        first_val = card.first
    else:
        first_val = 0

    # Check second repetition
    if card.second is not None:
        second_val = card.second
    else:
        second_val = 0

    # Check third repetition
    if card.third is not None:
        third_val = card.third
    else:
        third_val = 0

    # Now put them into your features list
    features = [
        first_val,
        second_val,
        third_val,
        delay_sec,
        cons_sec,
        term_dir
    ]

    # Calculate Z
    z = intercept
    for val, coef in zip(features, coefficients):
        z += val * coef
    
    # Logistic Sigmoid Function
    prob_remembered = 1 / (1 + math.exp(-z))
    return prob_remembered


def get_card_probability(item, reg_coefs, reg_intercept, direct):
    """
    Standard function defined outside to calculate the recall probability.
    """
    card_obj = item[0]
    return calculate_forget_prob(card_obj, reg_coefs, reg_intercept, direct)

def flashcards(path=path, alg='sm2', granu=0.85, direct='term'):
    # Initialise the vocabulary and metadata
    vocab, pkl_name, vocab_row = load_vocabulary(path)
    session_queue = []
    session_tracker = {} 
    reg_coefs = None
    reg_intercept = 0

    while True:
        today = date.today()
        csv_name = 'observations_' + pkl_name + '.csv'

        # QUEUE REFILL LOGIC
        should_refill = False
        
        if alg == 'sm2':
            if len(session_queue) < SESSION_LEN:
                should_refill = True
        else:
            if not session_queue:
                should_refill = True
            else:
                if reg_coefs is not None:
                    probs = []
                    for item in session_queue:
                        p = get_card_probability(item, reg_coefs, reg_intercept, direct)
                        probs.append(p)
                    
                    if max(probs) > granu:
                        should_refill = True

        if should_refill:
            new_cards = []
            for c in vocab:
                if c.next_review <= today or c.rep == 0:
                    if c not in session_tracker:
                        new_cards.append(c)
            
            if len(new_cards) > 0:
                first_new_card = new_cards[0]
                session_queue.insert(0, (first_new_card, 0))
                session_tracker[first_new_card] = 0

        if not session_queue:
            print("All caught up!")
            break

        # SORTING 
        if alg == 'a':
            if reg_coefs is not None:
                # Create a list of tuples: (probability, tie_breaker, original_item)
                temp_list = []
                for item in session_queue:
                    card_obj = item[0]
                    prob = get_card_probability(item, reg_coefs, reg_intercept, direct)
                    
                    # We add card_obj.term as a tie-breaker. 
                    # If probabilities are equal, Python sorts by the word alphabetically.
                    temp_list.append((prob, card_obj.term, item))
                
                # Sort the temporary list
                temp_list.sort()
                
                # Rebuild the session_queue from the sorted results
                new_sorted_queue = []
                for triple in temp_list:
                    # The original item is now at index 2 because we added the term at index 1
                    new_sorted_queue.append(triple[2])
                
                session_queue = new_sorted_queue

        # CARD PRESENTATION
        current_card, current_rep = session_queue.pop(0)
        
        display(current_card, pkl_name, alg, granu, direct)
        empty_rows(2)
        
        progress_text = "Session progress: " + str(current_rep) + "/" + str(SUCCESS_TARGET)
        print(progress_text)

        action = input("Action: ")
        action = action.lower()

        # Action validation
        valid_action = False
        for a in ACTIONS:
            if action == a:
                valid_action = True
        
        if valid_action == False:
            print("Invalid action selected.")
            session_queue.insert(0, (current_card, current_rep))
            continue

        if action == 'x': 
            save_vocab(vocab, pkl_name, vocab_row)
            break
            
        if action == 'd':
            direct = input("Enter the direction (term, def): ")
            direct = direct.lower()
            session_queue.insert(0, (current_card, current_rep))
            continue

        if action == 'a':
            alg = 'a'
            try:
                results = regression(csv_name)
                reg_coefs = results[0]
                reg_intercept = results[1]
                print("Logistic Regression Model Loaded.")
            except:
                print("Not enough data for regression yet.")
                alg = 'sm2'
            
            session_queue.insert(0, (current_card, current_rep))
            continue

        if action == 'p':
            display(current_card, pkl_name, alg, granu, direct)
            reveal(current_card, direct)
            
            grade_prompt = "Grade " + str(GRADES) + ": "
            grade_input = input(grade_prompt)
            grade_input = grade_input.lower()
            
            if grade_input in GRADES:
                numeric_grade = GRADES.index(grade_input)

                # Update state
                current_card.third = current_card.second
                current_card.second = current_card.first
                current_card.first = numeric_grade
                current_card.third_time = current_card.second_time
                current_card.second_time = current_card.first_time
                current_card.first_time = datetime.now()

                write_obs(current_card, numeric_grade, direct, pkl_name)
                current_card.update_schedule(numeric_grade)

                # SESSION PROGRESS MANAGEMENT
                if numeric_grade >= 3:
                    new_rep_count = current_rep + 1
                    if new_rep_count < SUCCESS_TARGET:
                        queue_len = len(session_queue)
                        if queue_len < REAPPEAR_GAP:
                            insert_pos = queue_len
                        else:
                            insert_pos = REAPPEAR_GAP
                        session_queue.insert(insert_pos, (current_card, new_rep_count))
                    else:
                        print("Mastered for today!")
                else:
                    queue_len = len(session_queue)
                    if queue_len < 5:
                        insert_pos = queue_len
                    else:
                        insert_pos = 5
                    session_queue.insert(insert_pos, (current_card, 0))


flashcards()

