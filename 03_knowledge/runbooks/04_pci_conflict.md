---
id: RB-04
title: Handover failures after a Physical Cell ID change
keywords: PCI, physical cell identity, cell ID, PCI collision, PCI confusion, neighbour, neighbour relation, ANR, handover failure, handover success rate, dropped calls, SON, configuration change, rollback
faults: pci_conflict
source: 3GPP TS 36.300 clauses 22.3.2a (ANR) and 22.3.5 (PCI selection); 3GPP TR 36.902 clause 4.4 (collision-free and confusion-free PCI); 3GPP TS 32.500 (SON requirements for PCI)
---
# Handover failures after a Physical Cell ID change

Each cell broadcasts a short Physical Cell Identity (PCI). Phones report the cells they hear by PCI, and the serving
cell uses its neighbour list (kept by the Automatic Neighbour Relation function, TS 36.300) to turn that PCI into a
handover target. PCIs are reused across a network, so 3GPP TR 36.902 asks that each assignment is collision-free (the
PCI is unique in the area the cell covers) and confusion-free (a cell has no two neighbours with the same PCI). Two
cells with one PCI in the same area interfere and phones cannot tell them apart. When two neighbours of a cell share
a PCI, that cell cannot work out the right handover target from the phone's report (TS 36.300). Handovers fail or go
to the wrong cell, and calls drop at the cell edge while the cell itself looks healthy.

## Recognise it
- Handover success on one cell, or a pair of cells, far below the usual level, with no hardware alarm and normal load.
- The cell has the same PCI as one of its neighbours, or as another neighbour of a cell next to it.
- A PCI change on that cell in the change log shortly before the drop. With SON the value may come from automatic
  PCI assignment; TS 32.500 asks the network to report each PCI it selects and the reason for a change.

## Fix
1. Read the cell's PCI and the PCI of each of its neighbours. Two neighbours on one value is the fault.
2. Read the change log to find the PCI change and the value before it.
3. Set the PCI of the cell that changed back to its old value, or to a value no neighbour uses. Change only that
   cell; cells that do not clash stay as they are. Restarting the sites does not help: the clash stays.
4. Read the cell again until handover success returns to its usual level.
5. Tell the RAN team, so the PCI plan, or the list of allowed PCIs given to the cell (TS 36.300 clause 22.3.5),
   no longer offers the clashing value.

## In PulseNet
The cell raises `performanceDegraded`, with handover success far below the usual 98 %. `get_asset` on the cell shows
`config.pci` and its `neighbours`; compare with each neighbour's `pci`. `get_change_log` shows the PCI change. Fix
with `update_config` on that cell, setting `pci`, back to the value before the change (or any value no neighbour
uses) (needs approval). A ticket to team `ran` is optional.
