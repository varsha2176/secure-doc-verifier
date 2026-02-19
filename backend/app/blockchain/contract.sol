// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract DocumentVerification {

    struct Document {
        string  documentHash;
        uint256 timestamp;
        address verifier;
        bool    exists;
    }

    mapping(string => Document) public documents;

    event DocumentRegistered(
        string  indexed documentHash,
        uint256 timestamp,
        address verifier
    );

    function registerDocument(string memory _documentHash) public {
        require(!documents[_documentHash].exists, "Already registered");

        documents[_documentHash] = Document({
            documentHash: _documentHash,
            timestamp:    block.timestamp,
            verifier:     msg.sender,
            exists:       true
        });

        emit DocumentRegistered(_documentHash, block.timestamp, msg.sender);
    }

    function verifyDocument(string memory _documentHash)
        public view
        returns (bool exists, uint256 timestamp, address verifier)
    {
        Document memory doc = documents[_documentHash];
        return (doc.exists, doc.timestamp, doc.verifier);
    }
}