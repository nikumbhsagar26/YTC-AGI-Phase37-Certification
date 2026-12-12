import json
import os
import copy
from datetime import datetime

class YTCBrain:

    def __init__(self):
        self.name = "Your Thinking Companion"
        self.version = "0.8"
        self.memory = []
        self.knowledge = []

        folder = os.path.dirname(os.path.abspath(__file__))

        self.backup_folder = os.path.join(folder, "YTC_Backups")
        os.makedirs(self.backup_folder, exist_ok=True)

        self.memory_file = os.path.join(folder, "ytc_memory.json")
        self.knowledge_file = os.path.join(folder, "ytc_knowledge.json")

        self.load_memory()
        self.load_knowledge()

    def validate_memory_data(self, data):
        """Validate memory data and return a safe copy."""
        if not isinstance(data, list):
            raise ValueError("Memory must be a list!")

        validated = copy.deepcopy(data)

        for item in validated:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("Invalid memory entry!")

        return validated

    def validate_knowledge_data(
        self, data, normalize_categories=False
    ):
        """Validate knowledge entries and optionally normalize categories."""
        if not isinstance(data, list):
            raise ValueError("Knowledge must be a list!")

        validated = copy.deepcopy(data)

        for item in validated:
            if not isinstance(item, dict):
                raise ValueError("Invalid knowledge entry!")

            if (
                not isinstance(item.get("topic"), str)
                or not item["topic"].strip()
            ):
                raise ValueError("Invalid knowledge topic!")

            if (
                not isinstance(item.get("information"), str)
                or not item["information"].strip()
            ):
                raise ValueError("Invalid knowledge information!")

            if "category" not in item:
                if normalize_categories:
                    item["category"] = "Uncategorized"
            elif not isinstance(item["category"], str):
                raise ValueError("Invalid knowledge category!")
            elif not item["category"].strip():
                if normalize_categories:
                    item["category"] = "Uncategorized"
                else:
                    raise ValueError("Invalid knowledge category!")

        return validated

    def save_memory(self):
        self.memory = self.validate_memory_data(self.memory)

        temp_file = self.memory_file + ".tmp"

        try:
            with open(
                temp_file, "w", encoding="utf-8"
            ) as file:
                json.dump(
                    self.memory,
                    file,
                    ensure_ascii=False,
                    indent=4
                )
                file.flush()
                os.fsync(file.fileno())

            os.replace(temp_file, self.memory_file)

            print("YTC: Memory saved!")

        except Exception:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            raise

    def load_memory(self):

        if not os.path.exists(self.memory_file):
            print("YTC: Memory file not found. Starting empty.")
            return False

        try:
            with open(
                self.memory_file, "r", encoding="utf-8"
            ) as file:
                data = json.load(file)

            self.memory = self.validate_memory_data(data)
            print("YTC: Memory loaded!")
            return True

        except (json.JSONDecodeError, ValueError) as error:
            print("YTC: Memory validation failed:", error)
            return False

        except Exception as error:
            print("YTC: Memory loading failed:", error)
            return False
    
    def remember(self, information):
        if not isinstance(information, str) or not information.strip():
            print("YTC: Invalid memory information!")
            return False

        old_memory = self.memory.copy()

        self.memory.append(information)

        try:
            self.save_memory()
            return True

        except Exception as error:
            self.memory = old_memory
            print("YTC: Memory save failed:", error)
            return False

    def save_knowledge(self):
        self.knowledge = self.validate_knowledge_data(
            self.knowledge,
            normalize_categories=False
        )

        temp_file = self.knowledge_file + ".tmp"

        try:
            with open(
                temp_file, "w", encoding="utf-8"
            ) as file:
                json.dump(
                    self.knowledge,
                    file,
                    ensure_ascii=False,
                    indent=4
                )
                file.flush()
                os.fsync(file.fileno())

            os.replace(temp_file, self.knowledge_file)

            print("YTC: Knowledge saved!")

        except Exception:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            raise

    def load_knowledge(self):

        if not os.path.exists(self.knowledge_file):
            print("YTC: Knowledge file not found. Starting empty.")
            return False

        try:
            with open(
                self.knowledge_file, "r", encoding="utf-8"
            ) as file:
                data = json.load(file)

            self.knowledge = self.validate_knowledge_data(
                data,
                normalize_categories=True
            )

            print("YTC: Knowledge loaded!")
            return True

        except (json.JSONDecodeError, ValueError) as error:
            print("YTC: Knowledge validation failed:", error)
            return False

        except Exception as error:
            print("YTC: Knowledge loading failed:", error)
            return False

    def smart_hybrid_reload(self):

        print("\nYTC: Smart Hybrid Reload Started!")

        result = {
            "memory": False,
            "knowledge": False,
            "overall": False
        }

        # Reload Memory independently
        try:
            result["memory"] = self.load_memory()

        except Exception as error:
            print("YTC: Memory Reload Controller Error:", error)

        # Reload Knowledge independently
        try:
            result["knowledge"] = self.load_knowledge()

        except Exception as error:
            print("YTC: Knowledge Reload Controller Error:", error)

        result["overall"] = (
            result["memory"] and result["knowledge"]
        )

        print("\nYTC: Smart Hybrid Reload Report")
        print("Memory Status:", result["memory"])
        print("Knowledge Status:", result["knowledge"])
        print("Overall Status:", result["overall"])

        return result

    def learn(self, topic, information, category):

        # Input validation
        if not isinstance(topic, str) or not topic.strip():
            print("YTC: Invalid topic!")
            return False

        if not isinstance(information, str) or not information.strip():
            print("YTC: Invalid information!")
            return False

        if not isinstance(category, str) or not category.strip():
            print("YTC: Invalid category!")
            return False

        category = category.strip()

        # Existing knowledge validation and duplicate checking
        for item in self.knowledge:

            if not isinstance(item, dict):
                print("YTC: Invalid existing knowledge entry!")
                return False

            old_topic = item.get("topic")
            old_information = item.get("information")

            if not isinstance(old_topic, str) or not isinstance(old_information, str):
                print("YTC: Invalid existing knowledge data!")
                return False

            if old_topic.strip().lower() == topic.strip().lower():
                print("YTC: Warning! This topic already exists.")
                print("YTC: Existing topic:", old_topic)
                print("YTC: Use update command to change it.")
                return False

            if old_information.strip().lower() == information.strip().lower():
                print("YTC: Warning! This information already exists.")
                print("YTC: Duplicate information detected.")
                return False

        # Preserve old RAM data
        old_knowledge = copy.deepcopy(self.knowledge)

        new_item = {
            "topic": topic,
            "information": information,
            "category": category
        }

        self.knowledge.append(new_item)

        try:
            self.save_knowledge()
            return True

        except Exception as error:
            self.knowledge = old_knowledge
            print("YTC: Knowledge save failed:", error)
            return False

    def show_knowledge(self):
        print("\nYTC Knowledge Base:")
        for item in self.knowledge:
            print("Topic:", item["topic"])
            print("Information:", item["information"])
            print("Category:", item.get("category", "Uncategorized"))
            print("--------------------")
      
    
   
    @staticmethod
    def _tokenize_search_text(text):
        """Create Unicode-aware tokens, including Devanagari combining marks."""
        import unicodedata

        tokens = []
        current = []

        for character in text.casefold():
            category = unicodedata.category(character)

            if category[0] in ("L", "N", "M"):
                current.append(character)
            else:
                if current:
                    tokens.append("".join(current))
                    current = []

        if current:
            tokens.append("".join(current))

        return tokens

    @staticmethod
    def _contains_token_phrase(text_tokens, query_tokens):
        """Return True when query tokens occur consecutively in text tokens."""
        if not query_tokens or len(query_tokens) > len(text_tokens):
            return False

        phrase_length = len(query_tokens)

        for position in range(len(text_tokens) - phrase_length + 1):
            if text_tokens[position:position + phrase_length] == query_tokens:
                return True

        return False

    @staticmethod
    def _contains_token_pattern(text_tokens, alternatives):
        """Match consecutive tokens using synonym alternatives."""

        if not alternatives or len(alternatives) > len(text_tokens):
            return False

        pattern_length = len(alternatives)

        for position in range(
            len(text_tokens) - pattern_length + 1
        ):
            matched = all(
                text_tokens[position + offset] in alternatives[offset]
                for offset in range(pattern_length)
            )

            if matched:
                return True

        return False

    
    def search_knowledge(self, search_topic):
        print("\nYTC: Knowledge Intelligence Search...")

        # STEP 1: Validate search input
        if not isinstance(search_topic, str):
            print("YTC: Search query must be text!")
            return []

        query = search_topic.casefold().strip()

        if not query:
            print("YTC: Please enter a search query!")
            return []

        # STEP 2: Synonym Mapping
        synonym_map = {
            "शिक्षण": ["education", "learning"],
            "education": ["शिक्षण", "learning"],
            "learning": ["शिक्षण", "education"],
            "विज्ञान": ["science"],
            "science": ["विज्ञान"],
            "ज्ञान": ["knowledge"],
            "knowledge": ["ज्ञान"]
        }

        query_tokens = self._tokenize_search_text(query)

        if not query_tokens:
            print("YTC: No matching knowledge found.")
            return []

        # STEP 3: Build alternatives for each query token
        query_alternatives = []

        for token in query_tokens:
            alternatives = [token] + synonym_map.get(token, [])

            query_alternatives.append(
                set(alternatives)
            )

        # STEP 4: Calculate relevance scores
        ranked_results = []

        for index, item in enumerate(self.knowledge):

            if not isinstance(item, dict):
                continue

            topic = item.get("topic", "")
            information = item.get("information", "")
            category = item.get("category", "Uncategorized")

            if not all(
                isinstance(value, str)
                for value in (topic, information, category)
            ):
                continue

            topic_tokens = self._tokenize_search_text(topic)
            information_tokens = self._tokenize_search_text(
                information
            )
            category_tokens = self._tokenize_search_text(
                category
            )

            content_tokens = (
                topic_tokens
                + information_tokens
                + category_tokens
            )

            information_token_set = set(information_tokens)

            # STEP 5: Match synonyms without generating combinations

            topic_phrase = self._contains_token_pattern(
                topic_tokens,
                query_alternatives
            )

            information_phrase = self._contains_token_pattern(
                information_tokens,
                query_alternatives
            )

            category_phrase = self._contains_token_pattern(
                category_tokens,
                query_alternatives
            )

            all_words_match = all(
                any(
                    alternative in content_tokens
                    for alternative in alternatives
                )
                for alternatives in query_alternatives
            )

            if not (
                topic_phrase
                or information_phrase
                or category_phrase
                or all_words_match
            ):
                continue

            # STEP 6: Existing score rules

            score = 0

            # Exact Topic Match
            topic_exact = (
                len(topic_tokens) == len(query_alternatives)
                and topic.casefold().strip()
                == " ".join(topic_tokens)
                and all(
                    topic_tokens[position] in alternatives
                    for position, alternatives
                    in enumerate(query_alternatives)
                )
            )

            if topic_exact:
                score += 100

            # Topic Phrase Match
            elif topic_phrase:
                score += 50

            # Information Phrase Match
            if information_phrase:
                score += 40

            # Information Word Match
            for alternatives in query_alternatives:
                if any(
                    word in information_token_set
                    for word in alternatives
                ):
                    score += 10

            # Category Phrase Match
            if category_phrase:
                score += 5

            if score > 0:
                ranked_results.append(
                    (score, index, item)
                )

        # STEP 7: Stable sorting
        ranked_results.sort(
            key=lambda result: result[0],
            reverse=True
        )

        # STEP 8: Prepare structured results
        results = []

        for score, index, item in ranked_results:
            results.append({
                "topic": item["topic"],
                "information": item["information"],
                "category": item.get(
                    "category", "Uncategorized"
                ),
                "score": score,
                "index": index
            })

        # STEP 9: Display and return
        if not results:
            print("YTC: No matching knowledge found.")
            return []

        if results[0]["score"] >= 40:
            print("\nYTC: Ranked Phrase Matches Found!")
        else:
            print("\nYTC: Ranked Related Matches Found!")

        for result in results:
            print("Topic:", result["topic"])
            print("Information:", result["information"])
            print("Category:", result["category"])
            print("Relevance Score:", result["score"])
            print("--------------------")

        return results


    def search_category(self, search_category):
        print("\nYTC: Searching Category...")

        if not isinstance(search_category, str) or not search_category.strip():
            print("YTC: Invalid category search!")
            return False

        search_category = search_category.strip().casefold()
        found = False

        for item in self.knowledge:
            if not isinstance(item, dict):
                continue

            category = item.get("category", "Uncategorized")
            topic = item.get("topic")
            information = item.get("information")

            if not all(
                isinstance(value, str)
                for value in (category, topic, information)
            ):
                continue

            if search_category == category.strip().casefold():
                print("Topic:", topic)
                print("Information:", information)
                print("Category:", category)
                print("--------------------")
                found = True

        if not found:
            print("YTC: No knowledge in this category.")

        return found

    def show_categories(self):
        print("\nYTC Categories:")

        categories = set()

        for item in self.knowledge:
            if not isinstance(item, dict):
                continue

            category = item.get("category", "Uncategorized")

            if not isinstance(category, str):
                continue

            categories.add(category.strip() or "Uncategorized")

        if not categories:
            print("YTC: No categories found.")
            return

        for category in sorted(categories, key=str.casefold):
            print("-", category)

    def count_categories(self):
        print("\nYTC Category Count:")

        counts = {}

        for item in self.knowledge:
            if not isinstance(item, dict):
                continue

            category = item.get("category", "Uncategorized")

            if not isinstance(category, str):
                continue

            category = category.strip() or "Uncategorized"
            counts[category] = counts.get(category, 0) + 1

        if not counts:
            print("YTC: No knowledge found.")
            return

        for category, count in sorted(
            counts.items(), key=lambda pair: pair[0].casefold()
        ):
            print(category + ":", count)

    def update_category(self, topic, new_category):

        if not isinstance(topic, str) or not topic.strip():
            print("YTC: Invalid topic!")
            return False

        if not isinstance(new_category, str) or not new_category.strip():
            print("YTC: Invalid category!")
            return False

        found_item = None

        for item in self.knowledge:

            if not isinstance(item, dict):
                print("YTC: Invalid knowledge entry!")
                return False

            old_topic = item.get("topic")

            if not isinstance(old_topic, str):
                print("YTC: Invalid knowledge topic!")
                return False

            if old_topic.strip().lower() == topic.strip().lower():
                found_item = item
                break

        if found_item is None:
            print("YTC: Topic not found.")
            return False

        old_knowledge = copy.deepcopy(self.knowledge)

        try:
            found_item["category"] = new_category.strip()

            self.save_knowledge()

            print("YTC: Category updated!")
            return True

        except Exception as error:
            self.knowledge = old_knowledge

            print("YTC: Category update failed:", error)
            print("YTC: Previous knowledge restored.")

            return False

    def rename_category(self, old_category, new_category):

        if not isinstance(old_category, str) or not old_category.strip():
            print("YTC: Invalid old category!")
            return False

        if not isinstance(new_category, str) or not new_category.strip():
            print("YTC: Invalid new category!")
            return False

        old_category = old_category.strip().lower()
        new_category = new_category.strip()

        found = False

        for item in self.knowledge:

            if not isinstance(item, dict):
                print("YTC: Invalid knowledge entry!")
                return False

            category = item.get("category", "Uncategorized")

            if not isinstance(category, str):
                print("YTC: Invalid existing category!")
                return False

            if category.strip().lower() == old_category:
                found = True

        if not found:
            print("YTC: Category not found.")
            return False

        old_knowledge = copy.deepcopy(self.knowledge)

        try:
            for item in self.knowledge:
                category = item.get("category", "Uncategorized")

                if category.strip().lower() == old_category:
                    item["category"] = new_category

            self.save_knowledge()

            print("YTC: Category renamed successfully!")
            return True

        except Exception as error:
            self.knowledge = old_knowledge

            print("YTC: Category rename failed:", error)
            print("YTC: Previous knowledge restored.")

            return False

    def transfer_category(self, old_category, new_category):

        if not isinstance(old_category, str) or not old_category.strip():
            print("YTC: Invalid source category!")
            return False

        if not isinstance(new_category, str) or not new_category.strip():
            print("YTC: Invalid destination category!")
            return False

        old_category = old_category.strip().lower()
        new_category = new_category.strip()

        found = False

        for item in self.knowledge:

            if not isinstance(item, dict):
                print("YTC: Invalid knowledge entry!")
                return False

            category = item.get("category", "Uncategorized")

            if not isinstance(category, str):
                print("YTC: Invalid existing category!")
                return False

            if category.strip().lower() == old_category:
                found = True

        if not found:
            print("YTC: Source category not found.")
            return False

        old_knowledge = copy.deepcopy(self.knowledge)

        try:
            for item in self.knowledge:

                category = item.get("category", "Uncategorized")

                if category.strip().lower() == old_category:
                    item["category"] = new_category

            self.save_knowledge()

            print("YTC: Category transfer successful!")
            return True

        except Exception as error:
            self.knowledge = old_knowledge

            print("YTC: Category transfer failed:", error)
            print("YTC: Previous knowledge restored.")

            return False

    def update_knowledge(self, update_topic, new_information):

        # Input validation
        if not isinstance(update_topic, str) or not update_topic.strip():
            print("YTC: Invalid topic!")
            return False

        if not isinstance(new_information, str) or not new_information.strip():
            print("YTC: Invalid information!")
            return False

        # Find topic
        found_item = None

        for item in self.knowledge:

            if not isinstance(item, dict):
                print("YTC: Invalid knowledge entry!")
                return False

            topic = item.get("topic")

            if not isinstance(topic, str):
                print("YTC: Invalid knowledge topic!")
                return False

            if topic.strip().lower() == update_topic.strip().lower():
                found_item = item
                break

        if found_item is None:
            print("YTC: Knowledge not found.")
            return False

        # Preserve old knowledge
        old_knowledge = copy.deepcopy(self.knowledge)

        try:
            found_item["information"] = new_information

            self.save_knowledge()

            print("YTC: Knowledge updated!")
            return True

        except Exception as error:
            self.knowledge = old_knowledge

            print("YTC: Knowledge update failed:", error)
            print("YTC: Previous knowledge restored.")

            return False

    def delete_knowledge(self, delete_topic):
        if not isinstance(delete_topic, str) or not delete_topic.strip():
            print("YTC: Invalid topic!")
            return False

        delete_topic = delete_topic.strip().lower()

        for item in self.knowledge:
            if not isinstance(item, dict):
                print("YTC: Invalid knowledge entry!")
                return False

            topic = item.get("topic")

            if not isinstance(topic, str):
                print("YTC: Invalid knowledge topic!")
                return False

            if topic.strip().lower() == delete_topic:

                print("YTC: Topic found:", topic)

                confirm = input(
                    "YTC: Delete this knowledge? (yes/no): "
                )

                if confirm.lower().strip() != "yes":
                    print("YTC: Delete cancelled.")
                    return False

                print("YTC: Creating safety backup...")

                backup_name = self.backup_data()

                if not backup_name:
                    print("YTC: Backup failed! Delete cancelled.")
                    return False

                if not self.check_backup_integrity(backup_name):
                    print("YTC: Backup integrity failed! Delete cancelled.")
                    return False

                old_knowledge = copy.deepcopy(self.knowledge)

                try:
                    self.knowledge.remove(item)
                    self.save_knowledge()

                    print("YTC: Knowledge deleted successfully!")
                    print("YTC: Delete Protection PASSED!")
                    return True

                except Exception as error:
                    self.knowledge = old_knowledge
                    print("YTC: Delete failed:", error)
                    print("YTC: Previous knowledge restored.")
                    return False

        print("YTC: Topic not found.")
        return False

    
    def backup_data(self):
        backup_file = None
        temp_file = None
        published = False

        try:
            # STEP 1: Create backup folder
            os.makedirs(
                self.backup_folder,
                exist_ok=True
            )

            # STEP 2: Generate unique filename
            timestamp = datetime.now().strftime(
                "%Y%m%d_%H%M%S_%f"
            )

            base_name = "ytc_backup_" + timestamp
            counter = 0

            while True:

                if counter == 0:
                    backup_name = base_name + ".json"
                else:
                    backup_name = (
                        base_name + "_" + str(counter) + ".json"
                    )

                backup_file = os.path.join(
                    self.backup_folder,
                    backup_name
                )

                temp_file = backup_file + ".tmp"

                if (
                    not os.path.exists(backup_file)
                    and not os.path.exists(temp_file)
                ):
                    break

                counter += 1

            # STEP 3: Prepare backup data
            data = {
                "memory": self.validate_memory_data(self.memory),
                "knowledge": self.validate_knowledge_data(
                    self.knowledge,
                    normalize_categories=True
                )
            }

            # STEP 4: Write temporary backup
            with open(
                temp_file,
                "x",
                encoding="utf-8"
            ) as file:

                json.dump(
                    data,
                    file,
                    ensure_ascii=False,
                    indent=4
                )

                file.flush()
                os.fsync(file.fileno())

            # STEP 5: Publish backup atomically
            os.replace(
                temp_file,
                backup_file
            )

            published = True

            # STEP 6: Verify final backup
            if not self.check_backup_integrity(
                backup_name
            ):
                raise ValueError(
                    "Backup integrity check failed!"
                )

            # STEP 7: Success
            print("YTC: Backup created successfully!")
            print("YTC: Backup file:", backup_file)

            return backup_name

        except Exception as error:

            # STEP 8: Remove incomplete files
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except OSError:
                    pass

            if (
                published
                and backup_file
                and os.path.exists(backup_file)
            ):
                try:
                    os.remove(backup_file)
                except OSError:
                    pass

            print(
                "YTC: Backup creation failed:",
                error
            )

            return None

    def list_backups(self):
        try:
            if not os.path.exists(self.backup_folder):
                print("YTC: No backup folder found.")
                return []

            files = sorted(os.listdir(self.backup_folder))

            backups = [
                name for name in files
                if (
                    name.startswith("ytc_backup_")
                    and name.endswith(".json")
                    and os.path.isfile(
                        os.path.join(self.backup_folder, name)
                    )
                )
            ]

            if not backups:
                print("YTC: No backups available.")
                return []

            print("\nYTC Available Backups:")

            for name in backups:
                print("-", name)

            return backups

        except Exception as error:
            print("YTC: Backup listing failed:", error)
            return []
   
    def delete_backup(self, backup_name):
        try:
            backup_folder = self.backup_folder

            if (
                os.path.basename(backup_name) != backup_name
                or not backup_name.startswith("ytc_backup_")
                or not backup_name.endswith(".json")
            ):
                print("YTC: Invalid backup filename!")
                return

            backup_file = os.path.join(
                backup_folder, backup_name
            )

            if not os.path.isfile(backup_file):
                print("YTC: Backup file not found!")
                return

            confirm = input(
                "YTC: Delete this backup permanently? (yes/no): "
            )

            if confirm.lower().strip() != "yes":
                print("YTC: Backup deletion cancelled.")
                return

            os.remove(backup_file)

            print("YTC: Backup deleted successfully!")

        except Exception as error:
            print("YTC: Backup deletion failed:", error)


    def check_backup_integrity(self, backup_name):
        try:
            backup_folder = self.backup_folder

            # STEP 1: Validate backup filename
            if (
                not isinstance(backup_name, str)
                or os.path.basename(backup_name) != backup_name
                or not backup_name.startswith("ytc_backup_")
                or not backup_name.endswith(".json")
            ):
                print("YTC: Invalid backup filename!")
                return False

            backup_file = os.path.join(
                backup_folder, backup_name
            )

            if not os.path.isfile(backup_file):
                print("YTC: Backup file not found!")
                return False

            # STEP 2: Load backup JSON
            with open(
                backup_file, "r", encoding="utf-8"
            ) as file:
                data = json.load(file)

            # STEP 3: Validate root structure
            if not isinstance(data, dict):
                print("YTC: Backup structure is invalid!")
                return False

            if (
                "memory" not in data
                or "knowledge" not in data
            ):
                print("YTC: Backup data is incomplete!")
                return False

            memory_data = data["memory"]
            knowledge_data = data["knowledge"]

            # STEP 4: Use the same validators as Save/Load.
            self.validate_memory_data(memory_data)

            # Older backups may omit or contain blank categories.
            # These are recoverable because Restore normalizes them.
            self.validate_knowledge_data(
                knowledge_data,
                normalize_categories=True
            )

            # STEP 6: Integrity check successful
            print("YTC: Backup Integrity Check PASSED!")
            print("YTC: Backup JSON is valid.")
            print(
                "YTC: Memory and Knowledge structures "
                "are valid."
            )

            return True

        except json.JSONDecodeError:
            print("YTC: Backup JSON file is corrupted!")
            return False

        except Exception as error:
            print("YTC: Integrity Check failed:", error)
            return False
        
    def restore_data(self, backup_file):
        try:
            # STEP 1: Validate backup path
            if not isinstance(backup_file, str):
                print("YTC: Invalid backup path!")
                return False

            backup_folder = os.path.realpath(
                self.backup_folder
            )

            requested_path = os.path.realpath(
                backup_file
            )
            if os.path.commonpath([
                backup_folder, requested_path
            ]) != backup_folder:
                print("YTC: Unauthorized backup path!")
                return False

            if not os.path.isfile(requested_path):
                print("YTC: Backup file not found!")
                return False

            backup_name = os.path.basename(requested_path)

            if (
                not backup_name.startswith("ytc_backup_")
                or not backup_name.endswith(".json")
            ):
                print("YTC: Invalid backup filename!")
                return False

            # STEP 2: Read and validate backup JSON
            with open(
                requested_path, "r", encoding="utf-8"
            ) as file:
                data = json.load(file)

            if not isinstance(data, dict):
                print("YTC: Invalid backup format!")
                return False

            memory_data = data.get("memory")
            knowledge_data = data.get("knowledge")

            try:
                memory_data = self.validate_memory_data(
                    memory_data
                )
                knowledge_data = self.validate_knowledge_data(
                    knowledge_data,
                    normalize_categories=True
                )
            except ValueError as error:
                print("YTC: Backup validation failed:", error)
                return False

            print("YTC: Backup validation PASSED!")

            # STEP 3: Confirm restore
            confirm = input(
                "YTC: Restore this backup? (yes/no): "
            )

            if confirm.lower().strip() != "yes":
                print("YTC: Restore cancelled.")
                return False

            # STEP 4: Preserve old RAM data
            old_memory = copy.deepcopy(self.memory)
            old_knowledge = copy.deepcopy(self.knowledge)

            # STEP 5: Preserve exact old disk files
            old_memory_exists = os.path.isfile(
                self.memory_file
            )
            old_knowledge_exists = os.path.isfile(
                self.knowledge_file
            )

            old_memory_disk = None
            old_knowledge_disk = None

            if old_memory_exists:
                with open(self.memory_file, "rb") as file:
                    old_memory_disk = file.read()

            if old_knowledge_exists:
                with open(self.knowledge_file, "rb") as file:
                    old_knowledge_disk = file.read()

            # STEP 6: Create and verify safety backup
            print("YTC: Creating safety backup...")

            safety_backup = self.backup_data()

            if not safety_backup:
                print("YTC: Safety backup failed!")
                return False

            if not self.check_backup_integrity(
                safety_backup
            ):
                print("YTC: Safety backup integrity failed!")
                return False

            # STEP 7: Atomic disk recovery helper
            def restore_disk_file(
                file_path, existed, old_content
            ):
                temp_file = file_path + ".restore.tmp"

                try:
                    if not existed:
                        if os.path.exists(file_path):
                            os.remove(file_path)

                        return True

                    with open(temp_file, "wb") as file:
                        file.write(old_content)
                        file.flush()
                        os.fsync(file.fileno())

                    os.replace(temp_file, file_path)

                    return True

                finally:
                    if os.path.exists(temp_file):
                        os.remove(temp_file)

            # STEP 8: Restore new data
            try:
                self.memory = memory_data
                self.knowledge = knowledge_data

                self.save_memory()
                self.save_knowledge()

                print("YTC: Memory restored successfully!")
                print("YTC: Knowledge restored successfully!")
                print("YTC: Restore Protection PASSED!")

                return True

            except Exception as error:

                print("YTC: Restore failed:", error)

                # STEP 9: Restore old RAM
                self.memory = old_memory
                self.knowledge = old_knowledge

                # STEP 10: Attempt both disk recoveries
                rollback_errors = []

                try:
                    restore_disk_file(
                        self.memory_file,
                        old_memory_exists,
                        old_memory_disk
                    )
                except Exception as rollback_error:
                    rollback_errors.append(
                        "Memory: " + str(rollback_error)
                    )

                try:
                    restore_disk_file(
                        self.knowledge_file,
                        old_knowledge_exists,
                        old_knowledge_disk
                    )
                except Exception as rollback_error:
                    rollback_errors.append(
                        "Knowledge: " + str(rollback_error)
                    )

                # STEP 11: Report recovery status
                if rollback_errors:
                    print(
                        "YTC: Rollback incomplete!"
                    )

                    for message in rollback_errors:
                        print("YTC:", message)

                    print(
                        "YTC: RAM restored, but disk recovery "
                        "needs attention."
                    )

                else:
                    print(
                        "YTC: Previous RAM and disk data "
                        "restored successfully."
                    )

                return False

        except json.JSONDecodeError:
            print("YTC: Backup JSON is corrupted!")
            return False

        except Exception as error:
            print("YTC: Restore failed:", error)
            return False


    def read_backup_file(self, file_path):
        with open(
            file_path, "r", encoding="utf-8"
        ) as file:
            return json.load(file)
               
def main():
    ytc = YTCBrain()
    ytc.show_knowledge()

    while True:

        search_topic = input(
            "\nYTC: What topic should I search?\nYou: "
        )

        if search_topic.lower() == "exit":
            print("YTC: Goodbye!")
            break

        if search_topic.strip() == "":
            print("YTC: Please enter a topic.")
            continue

        if search_topic.lower() == "learn":
            topic = input(
                "YTC: What topic should I learn?\nYou: "
            )

            information = input(
                "YTC: What information should I learn?\nYou: "
            )

            category = input(
                "YTC: Which category?\nYou: "
            )

            ytc.learn(topic, information, category)
            continue

        if search_topic.lower() == "delete":
            delete_topic = input(
                "YTC: Which topic should I delete?\nYou: "
            )

            ytc.delete_knowledge(delete_topic)
            continue

        if search_topic.lower() == "update":
            update_topic = input(
                "YTC: Which topic should I update?\nYou: "
            )

            new_information = input(
                "YTC: What is the new information?\nYou: "
            )

            ytc.update_knowledge(
                update_topic, new_information
            )
            continue

        if search_topic.lower() == "show":
            ytc.show_knowledge()
            continue

        if search_topic.lower() == "category":
            search_category = input(
                "YTC: Which category should I search?\nYou: "
            )

            ytc.search_category(search_category)
            continue

        if search_topic.lower() == "categories":
            ytc.show_categories()
            continue

        if search_topic.lower() == "count":
            ytc.count_categories()
            continue

        if search_topic.lower() == "rename_category":
            old_category = input(
                "YTC: Which category should I rename?\nYou: "
            )

            new_category = input(
                "YTC: What is the new category name?\nYou: "
            )

            ytc.rename_category(old_category, new_category)
            continue

        if search_topic.lower() == "transfer_category":
            old_category = input(
                "YTC: Which category should I transfer from?\nYou: "
            )

            new_category = input(
                "YTC: Which category should I transfer to?\nYou: "
            )

            ytc.transfer_category(old_category, new_category)
            continue

        if search_topic.lower() == "change_category":
            update_topic = input(
                "YTC: Which topic should I change?\nYou: "
            )

            new_category = input(
                "YTC: What is the new category?\nYou: "
            )

            ytc.update_category(update_topic, new_category)
            continue

        if search_topic.lower() == "backup":
            ytc.backup_data()
            continue

        if search_topic.lower() == "backups":
            ytc.list_backups()
            continue

        if search_topic.lower() == "integrity":
            backups = ytc.list_backups()

            if not backups:
                continue

            backup_name = input(
                "YTC: Enter backup filename to check:\nYou: "
            )

            ytc.check_backup_integrity(backup_name)
            continue

        if search_topic.lower() == "delete_backup":
            backups = ytc.list_backups()

            if not backups:
                continue

            backup_name = input(
                "YTC: Enter backup filename to delete:\nYou: "
            )

            ytc.delete_backup(backup_name)
            continue

        if search_topic.lower() == "restore":
            backups = ytc.list_backups()

            if not backups:
                continue

            backup_name = input(
                "YTC: Enter backup filename:\nYou: "
            )

            folder = os.path.dirname(
                os.path.abspath(__file__)
            )

            backup_file = os.path.join(
                folder, "YTC_Backups", backup_name
            )

            ytc.restore_data(backup_file)
            continue

        ytc.search_knowledge(search_topic)


if __name__ == "__main__":
    main()

