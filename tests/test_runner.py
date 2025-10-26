# test_runner.py
"""
Automated Test Runner for MR Review Contest
This runs submitted solutions against test MRs and scores them
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from typing import Dict, List
import re

class MRReviewEvaluator:
    """Evaluates MR review outputs and assigns scores"""
    
    def __init__(self):
        self.max_scores = {
            "format_compliance": 20,
            "review_quality": 30,
            "business_alignment": 25,
            "execution": 15,
            "prompt_creativity": 10
        }
    
    def evaluate_format(self, output: str) -> int:
        """Check if output follows required format"""
        score = 0
        
        # Check for required headers
        if "### Dev Review" in output:
            score += 10
        if "### Business Review" in output:
            score += 10
        
        return score
    
    def evaluate_quality(self, output: str, mr_data: dict) -> int:
        """Evaluate review quality based on content"""
        score = 0
        
        # Check for key review elements (simplified)
        quality_indicators = [
            "bug", "issue", "concern", "improvement",
            "security", "performance", "best practice",
            "code quality", "refactor", "test"
        ]
        
        output_lower = output.lower()
        found_indicators = sum(1 for ind in quality_indicators if ind in output_lower)
        
        # Award points for thoroughness
        score = min(30, found_indicators * 3)
        
        return score
    
    def evaluate_business_alignment(self, output: str, story: str) -> int:
        """Check if review references story requirements"""
        score = 0
        
        # Extract key terms from story
        story_terms = set(story.lower().split())
        business_section = self._extract_business_review(output)
        
        if business_section:
            # Check if story terms are referenced
            referenced_terms = sum(1 for term in story_terms 
                                 if len(term) > 4 and term in business_section.lower())
            score = min(25, referenced_terms * 5)
        
        return score
    
    def evaluate_execution(self, executed: bool, error: str = None) -> int:
        """Check if code executed without errors"""
        if executed and not error:
            return 15
        elif executed:
            return 8  # Partial credit if it ran with minor errors
        return 0
    
    def _extract_business_review(self, output: str) -> str:
        """Extract business review section from output"""
        match = re.search(r"### Business Review(.+?)(?=###|$)", output, re.DOTALL)
        return match.group(1) if match else ""
    
    def calculate_total_score(self, scores: dict) -> int:
        """Calculate total score"""
        return sum(scores.values())


class ContestRunner:
    """Runs contestant submissions against test MRs"""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.evaluator = MRReviewEvaluator()
        self.results = []
    
    def load_test_cases(self, tier: str = "tier1") -> List[Dict]:
        """Load test MRs for a specific tier"""
        tier_dir = self.data_dir / tier
        test_cases = []
        
        if not tier_dir.exists():
            print(f"Warning: {tier_dir} does not exist")
            return test_cases
        
        # Find all diff files
        for diff_file in tier_dir.glob("*_diff.diff"):
            mr_id = diff_file.stem.replace("_diff", "")
            story_file = tier_dir / f"{mr_id}_story.txt"
            
            if story_file.exists():
                test_cases.append({
                    "id": mr_id,
                    "diff_file": str(diff_file),
                    "story_file": str(story_file),
                    "tier": tier
                })
        
        return test_cases
    
    def run_solution(self, solution_script: str, diff_file: str, story_file: str) -> Dict:
        """Run a contestant's solution and capture output"""
        try:
            result = subprocess.run(
                [sys.executable, solution_script, diff_file, story_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return {
                "executed": True,
                "output": result.stdout,
                "error": result.stderr if result.returncode != 0 else None,
                "return_code": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                "executed": False,
                "output": "",
                "error": "Execution timed out (30s limit)",
                "return_code": -1
            }
        except Exception as e:
            return {
                "executed": False,
                "output": "",
                "error": str(e),
                "return_code": -1
            }
    
    def evaluate_submission(self, solution_script: str, tier: str = "tier1") -> Dict:
        """Evaluate a solution against all test cases in a tier"""
        test_cases = self.load_test_cases(tier)
        
        if not test_cases:
            print(f"No test cases found for {tier}")
            return {"error": "No test cases found"}
        
        tier_results = {
            "solution": solution_script,
            "tier": tier,
            "test_results": [],
            "total_score": 0,
            "max_possible": 0
        }
        
        for test_case in test_cases:
            print(f"\\nRunning test: {test_case['id']}...")
            
            # Run solution
            run_result = self.run_solution(
                solution_script,
                test_case['diff_file'],
                test_case['story_file']
            )
            
            # Load story for evaluation
            with open(test_case['story_file'], 'r') as f:
                story = f.read()
            
            # Evaluate output
            scores = {
                "format_compliance": self.evaluator.evaluate_format(run_result['output']),
                "review_quality": self.evaluator.evaluate_quality(
                    run_result['output'], 
                    test_case
                ),
                "business_alignment": self.evaluator.evaluate_business_alignment(
                    run_result['output'],
                    story
                ),
                "execution": self.evaluator.evaluate_execution(
                    run_result['executed'],
                    run_result['error']
                ),
                "prompt_creativity": 0  # Manual evaluation needed
            }
            
            total = self.evaluator.calculate_total_score(scores)
            max_possible = sum(self.evaluator.max_scores.values())
            
            test_result = {
                "test_id": test_case['id'],
                "executed": run_result['executed'],
                "error": run_result['error'],
                "scores": scores,
                "total_score": total,
                "max_possible": max_possible
            }
            
            tier_results['test_results'].append(test_result)
            tier_results['total_score'] += total
            tier_results['max_possible'] += max_possible
            
            # Print immediate feedback
            print(f"  Format: {scores['format_compliance']}/{self.evaluator.max_scores['format_compliance']}")
            print(f"  Quality: {scores['review_quality']}/{self.evaluator.max_scores['review_quality']}")
            print(f"  Business: {scores['business_alignment']}/{self.evaluator.max_scores['business_alignment']}")
            print(f"  Execution: {scores['execution']}/{self.evaluator.max_scores['execution']}")
            print(f"  Total: {total}/{max_possible}")
        
        return tier_results
    
    def generate_report(self, results: Dict, output_file: str = "evaluation_report.json"):
        """Generate detailed evaluation report"""
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\\n{'='*70}")
        print("EVALUATION COMPLETE")
        print('='*70)
        print(f"Solution: {results['solution']}")
        print(f"Tier: {results['tier']}")
        print(f"Total Score: {results['total_score']}/{results['max_possible']}")
        percentage = (results['total_score'] / results['max_possible'] * 100) if results['max_possible'] > 0 else 0
        print(f"Percentage: {percentage:.1f}%")
        print(f"\\nDetailed report saved to: {output_file}")
        print('='*70)


def main():
    """Main entry point for test runner"""
    if len(sys.argv) < 2:
        print("Usage: python test_runner.py <solution_script> [tier]")
        print("Example: python test_runner.py mr_review_scaffold.py tier1")
        sys.exit(1)
    
    solution_script = sys.argv
    tier = sys.argv if len(sys.argv) > 2 else "tier1"
    
    if not os.path.exists(solution_script):
        print(f"Error: Solution script not found: {solution_script}")
        sys.exit(1)
    
    runner = ContestRunner()
    results = runner.evaluate_submission(solution_script, tier)
    
    if "error" not in results:
        runner.generate_report(results)
    else:
        print(f"Error: {results['error']}")


if __name__ == "__main__":
    main()
