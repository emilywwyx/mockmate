from __future__ import annotations

from typing import Any

PROBLEMS = [
    {
        'id': 'arrays_easy_two_sum',
        'title': 'Two Sum',
        'topic': 'Arrays',
        'difficulty': 'Easy',
        'description': 'Given an array of integers nums and an integer target, return the indices of the two numbers such that they add up to target.',
        'constraints': ['Assume exactly one valid solution unless you state otherwise.', 'The same element cannot be used twice.'],
        'examples': [
            {'input': 'nums = [2,7,11,15], target = 9', 'output': '[0,1]', 'explanation': 'nums[0] + nums[1] == 9'},
            {'input': 'nums = [3,2,4], target = 6', 'output': '[1,2]', 'explanation': ''},
        ],
        'clarifications': {
            'empty': 'For this interview version, treat the input as non-empty and assume a valid answer exists.',
            '0 length': 'A subarray or subset of length 0 is not relevant here because we are selecting two elements from the array.',
            'duplicate': 'Duplicates may appear unless the prompt explicitly says otherwise.',
            'negative': 'Yes, values can be negative unless you want to propose an optimization for non-negative inputs only.',
            'sorted': 'Do not assume the array is sorted.',
        },
        'hints': [
            'Think about what information you want to remember from previous elements.',
            'A hash map can help you check complements in O(1) average time.',
        ],
        'starter_templates': {
            'Python': 'def twoSum(nums, target):\n    \"\"\"\n    :type nums: List[int]\n    :type target: int\n    :rtype: List[int]\n    \"\"\"\n    # Write your solution here\n    pass',
            'Java': 'class Solution {\n    public int[] twoSum(int[] nums, int target) {\n        // Write your solution here\n        \n    }\n}',
            'JavaScript': '/**\n * @param {number[]} nums\n * @param {number} target\n * @return {number[]}\n */\nfunction twoSum(nums, target) {\n  // Write your solution here\n}\n',
            'Pseudocode': 'function twoSum(nums, target):\n    # Track seen values and their indices\n    # Return the two indices once you find the complement\n    return result',
        },
    },
    {
        'id': 'arrays_medium_longest_subarray_sum_k',
        'title': 'Longest Subarray With Sum K',
        'topic': 'Arrays',
        'difficulty': 'Medium',
        'description': 'Given an integer array and a target sum k, find the length of the longest contiguous subarray that sums to k.',
        'constraints': ['Assume the input can contain positive, zero, and negative values.', 'Return the maximum length, not the subarray itself.'],
        'examples': [
            {'input': 'nums = [1,-1,5,-2,3], k = 3', 'output': '4', 'explanation': 'The subarray [1,-1,5,-2] sums to 3'},
            {'input': 'nums = [-2,-1,2,1], k = 1', 'output': '2', 'explanation': ''},
        ],
        'clarifications': {
            'empty': 'You can treat the answer as 0 when no qualifying subarray exists.',
            '0 length': 'For this problem, an empty subarray is typically not counted toward the answer unless explicitly stated.',
            'duplicate': 'Duplicates are allowed and do not change the core approach.',
            'negative': 'Yes, negative numbers matter here and affect whether a sliding window works.',
            'sorted': 'Do not assume the array is sorted.',
        },
        'hints': [
            'Ask yourself what prefix sum value you wish you had seen earlier.',
            'Store the earliest index for a prefix sum so you maximize subarray length.',
        ],
        'starter_templates': {
            'Python': 'def longestSubarray(nums, k):\n    \"\"\"Return the max length of a contiguous subarray that sums to k.\"\"\"\n    # Write your solution here\n    pass',
            'Java': 'class Solution {\n    public int longestSubarray(int[] nums, int k) {\n        // Write your solution here\n        \n    }\n}',
            'JavaScript': 'function longestSubarray(nums, k) {\n  // Write your solution here\n}\n',
            'Pseudocode': 'function longestSubarray(nums, k):\n    # Use prefix sums and track the earliest index for each sum\n    return maxLength',
        },
    },
    {
        'id': 'strings_medium_longest_substring',
        'title': 'Longest Substring Without Repeating Characters',
        'topic': 'Strings',
        'difficulty': 'Medium',
        'description': 'Given a string s, find the length of the longest substring without repeating characters.',
        'constraints': ['The substring must be contiguous.', 'Characters may repeat anywhere in the string.'],
        'examples': [
            {'input': 's = "abcabcbb"', 'output': '3', 'explanation': 'The answer is "abc".'},
            {'input': 's = "bbbbb"', 'output': '1', 'explanation': ''},
        ],
        'clarifications': {
            'empty': 'An empty string should return 0.',
            'duplicate': 'Repeated characters are exactly what drives the sliding-window update.',
        },
        'hints': ['Think about a moving window and the last seen position of each character.'],
        'starter_templates': {
            'Python': 'def lengthOfLongestSubstring(s):\n    # Write your solution here\n    pass',
            'Java': 'class Solution {\n    public int lengthOfLongestSubstring(String s) {\n        // Write your solution here\n        \n    }\n}',
            'JavaScript': 'function lengthOfLongestSubstring(s) {\n  // Write your solution here\n}\n',
            'Pseudocode': 'function lengthOfLongestSubstring(s):\n    # Maintain a sliding window and last seen indices\n    return bestLength',
        },
    },
    {
        'id': 'trees_medium_level_order',
        'title': 'Binary Tree Level Order Traversal',
        'topic': 'Trees',
        'difficulty': 'Medium',
        'description': 'Given the root of a binary tree, return the level order traversal of its nodes values.',
        'constraints': ['The tree may be empty.', 'Return values level by level from left to right.'],
        'examples': [{'input': 'root = [3,9,20,null,null,15,7]', 'output': '[[3],[9,20],[15,7]]', 'explanation': ''}],
        'clarifications': {'empty': 'If the root is null, return an empty list.'},
        'hints': ['A queue is a natural fit when you want to process nodes one level at a time.'],
        'starter_templates': {
            'Python': 'def levelOrder(root):\n    # Write your solution here\n    pass',
            'Java': 'class Solution {\n    public List<List<Integer>> levelOrder(TreeNode root) {\n        // Write your solution here\n        \n    }\n}',
            'JavaScript': 'function levelOrder(root) {\n  // Write your solution here\n}\n',
            'Pseudocode': 'function levelOrder(root):\n    # Use a queue and process one level at a time\n    return levels',
        },
    },
    {
        'id': 'graphs_medium_num_islands',
        'title': 'Number of Islands',
        'topic': 'Graphs',
        'difficulty': 'Medium',
        'description': 'Given a 2D grid of 1s and 0s, count the number of islands.',
        'constraints': ['Cells are connected horizontally or vertically, not diagonally.'],
        'examples': [{'input': 'grid = [["1","1","0"],["1","0","0"],["0","0","1"]]', 'output': '2', 'explanation': ''}],
        'clarifications': {'diagonal': 'Do not connect diagonal cells unless the problem explicitly says so.'},
        'hints': ['You can explore connected land with DFS or BFS and mark visited cells.'],
        'starter_templates': {
            'Python': 'def numIslands(grid):\n    # Write your solution here\n    pass',
            'Java': 'class Solution {\n    public int numIslands(char[][] grid) {\n        // Write your solution here\n        \n    }\n}',
            'JavaScript': 'function numIslands(grid) {\n  // Write your solution here\n}\n',
            'Pseudocode': 'function numIslands(grid):\n    # Traverse each island with DFS or BFS\n    return count',
        },
    },
    {
        'id': 'dp_medium_coin_change',
        'title': 'Coin Change',
        'topic': 'Dynamic Programming',
        'difficulty': 'Medium',
        'description': 'Given coins of different denominations and a total amount, return the fewest number of coins needed to make up that amount.',
        'constraints': ['Return -1 if the amount cannot be formed.'],
        'examples': [{'input': 'coins = [1,2,5], amount = 11', 'output': '3', 'explanation': '11 = 5 + 5 + 1'}],
        'clarifications': {'empty': 'If amount is 0, the answer is 0.'},
        'hints': ['Think about the best answer for smaller amounts before the current one.'],
        'starter_templates': {
            'Python': 'def coinChange(coins, amount):\n    # Write your solution here\n    pass',
            'Java': 'class Solution {\n    public int coinChange(int[] coins, int amount) {\n        // Write your solution here\n        \n    }\n}',
            'JavaScript': 'function coinChange(coins, amount) {\n  // Write your solution here\n}\n',
            'Pseudocode': 'function coinChange(coins, amount):\n    # dp[x] = minimum coins needed for amount x\n    return answer',
        },
    },
]

DEFAULT_PROBLEM = PROBLEMS[0]

PROBLEMS_BY_KEY: dict[tuple[str, str], list[dict[str, Any]]] = {}
for item in PROBLEMS:
    PROBLEMS_BY_KEY.setdefault((item['topic'], item['difficulty']), []).append(item)
