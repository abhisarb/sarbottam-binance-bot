// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "forge-std/Test.sol";
import "../src/TWAPExecutor.sol";

contract TWAPExecutorTest is Test {
    TWAPExecutor public executor;
    address public user = address(0x1);
    
    function setUp() public {
        executor = new TWAPExecutor();
    }

    function testOwnerIsDeployer() public {
        assertEq(executor.owner(), address(this));
    }

    function testFailNonOwnerExecute() public {
        vm.prank(user);
        executor.executeSwap(address(0), address(0), address(0), 0, 0);
    }
}
