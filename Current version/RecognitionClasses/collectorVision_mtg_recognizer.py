"""
This class utilizes HanClinto/CollectorVision to recognize mtg cards, 
and then returns the corresponding scryfallID.
"""
from collections import defaultdict
import collector_vision as cvg
import numpy as np

# TODO: Add each of these exceptions to the GUI error log
class CollectorVisionException(Exception):
    """Base exception for all CollectorVision errors."""
    pass

class CatalogFetchingError(CollectorVisionException):
    """Raised when the Catalog fails to download or load."""
    pass

class ModelLoadError(CollectorVisionException):
    """Raised when the Cornelius/Milo ONNX model fails to load."""
    pass


class CollectorVisionScanner:
    def __init__(self, camera_index: int = 0, num_frames: int = 7, 
                 min_sharpness: float = 0.0, match_threshold: float = 0.78):
        # The "constants" inside of the class
        self.camera_index = camera_index
        self.num_frames = num_frames
        self.min_sharpness = min_sharpness
        self.match_threshold = match_threshold

        # Load the catalog
        self.catalog = None
        self.loadCatalog()

        # Initialize Cornelius (the card detector)
        self.detector = None
        self.loadCornelius()

    # ============================================================================
    # LOAD COLLECTORVISION <- Change this to Catalog v2
    # ============================================================================
    def loadCatalog(self) -> None:
        try:
            self.catalog = cvg.Catalog.load(
                "hf://HanClinto/milo/scryfall-mtg"
            )
        except:
            raise CatalogFetchingError() 

    def loadCornelius(self) -> None:
        try:
            self.detector = cvg.NeuralCornerDetector(
                provider = "auto"
            )
        except:
            raise ModelLoadError()

    # ============================================================================
    # Detect a card
    # ============================================================================
    def detect_frame(self, frame):
        """
        Run Cornelius on a single frame

        Returns the DetectionResult, or None if no usable card was found.
        """
        try:
            detection = self.detector.detect(frame)
        except Exception:
            return None

        if not detection.card_present:
            return None

        sharpness = getattr(detection, "sharpness", None)
        if sharpness is not None and sharpness < self.min_sharpness:
            return None

        return detection

    # ============================================================================
    # RETURN THE DEWARPED CARD
    # ============================================================================
    def get_dewarped_card(self, frame, detection=None):
        """Return the dewarped image of a card, 252 px by 352 px"""
        if detection is None:
            detection = self.detect_frame(frame)
            if detection is None:
                return None
        try:
            return detection.dewarp(frame)
        except Exception:
            return None
        
    # ============================================================================
    # THIS IS ONLY USED IN THE GUI INTERFACE FOR MOSS MACHINES. 
    # ============================================================================
    def get_array_of_frame(self, frame, detection=None):
        """Return a BGR numpy crop of the straightened card, or None."""
        if detection is None:
            detection = self.detect_frame(frame)
            if detection is None:
                return None
        try:
            pil_crop = detection.dewarp(frame)
        except Exception:
            return None
        return np.array(pil_crop)[:, :, ::-1]  # RGB -> BGR

    # ============================================================================
    # Recognize a card
    # ============================================================================
    def recognize_card(self, frame_burst: tuple) -> tuple[str, float]:
        """
            Identify a card based on a number of frames and their detections.
            Normal use case: 
                - Have a frame from camera
                - Run detection = detect_frame(frame) 
                - Create a tuple that is num_frames lone like ((frame, detection), (frame, detection), ...)
                - Call ID = recognize_card(said_tuple)
        
            Returns scryfall ID of best guess and confidence level, or None if recognition failed.
        """
        if not frame_burst:
            return None

        # ------------------------------------------------------------------------
        # Dewarp every frame
        # ------------------------------------------------------------------------
        observations = []
        for index, pair in enumerate(frame_burst):
            # Organized in (frame, detection) pairs
            try:
                crop = pair[1].dewarp(pair[0])
            except Exception as e:
                continue

            observations.append({
                "frame_number": index,
                "crop": crop,
                "sharpness": pair[1].sharpness
            })


        # ------------------------------------------------------------------------
        # Make sure we have something to recognize
        # ------------------------------------------------------------------------
        if not observations:
            print("========================================")
            print("WARNING: NO USABLE FRAMES")
            print("========================================")
            return None


        # =========================================================================
        # RUN MILO
        # =========================================================================
        results = []

        for observation in observations:
            try:
                embedding = self.catalog.embedder.embed(
                    observation["crop"]
                )

            except Exception as e:
                continue


            # --------------------------------------------------------------------
            # Search the reference catalog
            # --------------------------------------------------------------------
            hits = self.catalog.search(
                embedding,
                top_k=5
            )

            if not hits:
                continue

            results.append({
                "frame_number": observation["frame_number"],
                "sharpness": observation["sharpness"],
                "hits": hits
            })


        if not results:
            print("========================================")
            print("WARNING: MILO PRODUCED NO USABLE RESULTS")
            print("========================================")
            return None


        # =========================================================================
        # CONSENSUS
        # =========================================================================
        #
        # Each frame gives us something like:
        #
        #     [
        #         (0.97, "scryfall-id-A"),
        #         (0.82, "scryfall-id-B"),
        #         (0.75, "scryfall-id-C"),
        #     ]
        #
        # We combine the results from all frames.
        #
        # The simplest method is to let every frame vote for its best result.
        #
        # We also keep the similarity score so that a very strong match can
        # outweigh a weak match.
        #
        scores = defaultdict(float)
        votes = defaultdict(int)

        print()
        for result in results:
            # Best result from this frame
            similarity, card_id = result["hits"][0]

            # If the best result is under some threshold of confidence, 
            #  reject it
            if similarity < self.match_threshold:
                print(f"Frame {result["frame_number"]} with \
                    only {similarity} confidence rejected.")
                continue

            votes[card_id] += 1

            # Similarity is the strength of the match.
            scores[card_id] += float(similarity)


        # =========================================================================
        # FIND THE WINNER
        # =========================================================================
        if scores:
            winner = max(
                scores,
                key=scores.get
            )

            average_confidence = scores[winner] / votes[winner]

            print()
            print("========================================")
            print("FINAL RECOGNITION")
            print("========================================")
        
            print(f"Card ID: {winner}")
            print(f"Votes: {votes[winner]} / {len(results)}")
            print(f"Combined similarity: {scores[winner]:.4f}")
            print()

            return winner, average_confidence
        
        else:
            print()
            print("========================================")
            print("WARNING: FAILURE TO FIND MATCH")
            print("========================================")
            return None

def main():
    # Example code only
    cvScanner = CollectorVisionScanner(None)