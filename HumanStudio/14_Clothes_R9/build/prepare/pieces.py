"""What every separate piece of the six outfits is. comp: its number by size in the file (cl/*.npz), scale and lift: rough place on the figure, arm: angle of the arms against the vertical."""
O={
'knit':dict(scale=.712,lift=.72,arm=18,axis='body',pieces={'dress':dict(comp=[0])}),
'qipao_armor':dict(heel=.078,scale=1.287,lift=0.,arm=20,pieces={'dress':dict(comp=[0]),'boot_R':dict(comp=[1,9]),'boot_L':dict(comp=[2,10]),'glove_R':dict(comp=[3]),'glove_L':dict(comp=[4]),'pouch_L':dict(comp=[5]),'pouch_R':dict(comp=[6]),'shoulder_L':dict(comp=[7]),'shoulder_R':dict(comp=[8])}),
'coat':dict(scale=1.335,lift=0.,arm=13,pieces={'coat':dict(comp=[0,1,2])}),
'casual':dict(heel=.024,scale=1.277,lift=0.,arm=30,pieces={'jeans':dict(comp=[0]),'shirt':dict(comp=[1]),'shoe_L':dict(comp=[2]),'shoe_R':dict(comp=[3])}),
'rogue':dict(heel=.032,scale=1.304,lift=0.,arm=20,pieces={'trousers':dict(comp=[0]),'hood':dict(comp=[1]),'cape_side':dict(comp=[2]),'corset':dict(comp=[3]),'arm_L':dict(comp=[4]),'arm_R':dict(comp=[5]),'boot_L':dict(comp=[6]),'glove_R':dict(comp=[7]),'boot_R':dict(comp=[8]),'pauldron_R':dict(comp=[9]),'pauldron_L':dict(comp=[10]),'mask':dict(comp=[11])}),
'qipao_flower':dict(scale=.79,lift=0.,arm=22,pieces={'dress':dict(comp=[0]),'sleeve_L':dict(comp=[1]),'sleeve_R':dict(comp=[2]),'tassel_R':dict(comp=[3]),'tassel_L':dict(comp=[4]),'cord_a':dict(comp=[5]),'cord_b':dict(comp=[6]),'cord_c':dict(comp=[7]),'cord_d':dict(comp=[8])}),
}
