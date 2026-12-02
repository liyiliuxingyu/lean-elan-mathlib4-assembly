def portShadowWorker (x : UInt64) : UInt64 := x + 20
def portLocal (portShadowWorker : UInt64) : UInt64 := portShadowWorker * 3
def portShadowing (x : UInt64) : UInt64 := portShadowWorker (portLocal x)
