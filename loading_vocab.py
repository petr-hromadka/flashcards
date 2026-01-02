# This module laods vocabulary from a specified source

# Importing libraries
from cards import Cards
import pickle
import json

# Declaring constants
BEG_VOCAB_ROW = 43

def load_vocabulary(file_path):
    """
    (file_path str) -> 

    Loads data from a specified path file and creates a 
    """

    # Extract the name of the vocabulary file, get the text after slash
    pkl_name = file_path.split("/")[-1]
    # Drop the file extension
    pkl_name = pkl_name.split(".")[0]

    # List of cards
    vocab = []
    # The first row of actual vocabulary
    vocab_row = BEG_VOCAB_ROW

    # If there exist already loaded vocabulary load them
    try:
        with open(pkl_name + ".pkl", 'rb') as f_existing:
            saved_vocab = pickle.load(f_existing)
            vocab = saved_vocab["vocab"]
            vocab_row = saved_vocab["vocab_row"]

    except (FileNotFoundError):
        pass
        

    # Loading vocabulary
    with open(file_path, 'r') as fobj:
        file_vocab = fobj.readlines()

    # Initialise counter for error entries
    error_counter = 0

    # Extract the vocabulary from a dictionary file starting where vocab starts
    for i in range(vocab_row, len(file_vocab)):

        # Extract the text between ||
        word = []
        for part in file_vocab[i].split("|"):
            if part.strip():
                word.append(part.strip())

        # Try to add the new word to the vocabulary as card object
        try:
            vocab.append(Cards(word[0], word[1], word[2]))

        # If the row is not properly formatted skip it
        except (IndexError):
            error_counter += 1
            print('Unable to load word "' + file_vocab[i] + '" at row ' + str(i) + 
                  "\nTotal number of errors" + str(error_counter))


    # Set the new starting row for extracting the vocabulary
    vocab_row = len(file_vocab)


    # Retrun the vocabulary list
    return vocab, pkl_name, vocab_row

def load_vocabulary_json(file_path):
    """
    Loads data from a specified JSON file and creates Card objects.
    """
    # Extract the name for the pickle file
    pkl_name = file_path.split("/")[-1].split(".")[0]

    vocab = []
    
    # 1. Attempt to load existing progress from pickle
    try:
        with open(pkl_name + ".pkl", 'rb') as f_existing:
            saved_data = pickle.load(f_existing)
            vocab = saved_data["vocab"]
            # Note: vocab_row is less relevant for JSON as we usually 
            # load the whole dictionary, but we'll keep it for compatibility.
            old_vocab_size = saved_data.get("vocab_row", 0)
    except FileNotFoundError:
        old_vocab_size = 0

    # 2. Load the JSON dictionary
    try:
        with open(file_path, 'r') as fobj:
            json_data = json.load(fobj)
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"Error opening JSON file: {e}")
        return vocab, pkl_name, len(vocab)

    # 3. Process new words
    # We filter to only add words that aren't already in our vocab list
    existing_terms = {card.term for card in vocab}
    
    for term_key, data in json_data.items():
        if data['term'] not in existing_terms:
            # Create Card with: term, pronunciation, definition, and sentence
            new_card = Cards(
                data['term'], 
                data['pronunciation'], 
                data['definition'],
                sentence=data.get('sentence', "") # Using .get() in case it's missing
            )
            vocab.append(new_card)

    # Calculate current size for the next save
    vocab_row = len(vocab)

    return vocab, pkl_name, vocab_row