#!/usr/bin/env python3
"""Run isolated unittest suites with stdlib-only GitLab-compatible JUnit reports."""
import argparse
import os
from pathlib import Path
import sys
import time
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = {"main": ROOT, "legacy": ROOT / "onceki-0.1", "context": ROOT / "baglam-deneyi"}

class JUnit(unittest.TextTestResult):
    def __init__(self, *args):
        super().__init__(*args)
        self.cases = []
        self.start = 0
        self.current = None
    def startTest(self, test):
        super().startTest(test)
        self.start = time.perf_counter()
        cls, _, name = test.id().rpartition(".")
        self.current = ET.Element("testcase", classname=cls, name=name)
    def stopTest(self, test):
        self.current.set("time", f"{time.perf_counter()-self.start:.6f}")
        self.cases.append(self.current)
        super().stopTest(test)
    def mark(self, tag, message):
        node = ET.SubElement(self.current, tag, message=message.splitlines()[-1][:500])
        node.text = message
    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.mark("failure", self._exc_info_to_string(err, test))
    def addError(self, test, err):
        super().addError(test, err)
        self.mark("error", self._exc_info_to_string(err, test))
    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.mark("skipped", reason)
    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.mark("skipped", "Expected failure")
    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.mark("failure", "Unexpected success")
    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err:
            tag = "failure" if issubclass(err[0], test.failureException) else "error"
            self.mark(tag, self._exc_info_to_string(err, test))
    def write(self, path, suite):
        root = ET.Element("testsuite", name=suite, tests=str(self.testsRun),
                          failures=str(sum(c.find("failure") is not None for c in self.cases)),
                          errors=str(sum(c.find("error") is not None for c in self.cases)),
                          skipped=str(sum(c.find("skipped") is not None for c in self.cases)))
        root.extend(self.cases)
        path.parent.mkdir(parents=True, exist_ok=True)
        ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=FOLDERS, required=True)
    parser.add_argument("--junit", type=Path, required=True)
    ns=parser.parse_args()
    path=ns.junit.resolve()
    os.chdir(FOLDERS[ns.suite])
    sys.path.insert(0,str(FOLDERS[ns.suite]))
    suite=unittest.defaultTestLoader.discover(".")
    report=unittest.TextTestRunner(resultclass=JUnit, verbosity=2).run(suite)
    report.write(path,ns.suite)
    return 0 if report.testsRun and report.wasSuccessful() else 1

if __name__=="__main__":
    raise SystemExit(main())
