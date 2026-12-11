"""Independent conventional calculations for the finite, pinned THCE workloads."""
from __future__ import annotations

import math
import numpy as np

# Analytic Q8 presentation: index 0..3 = I,A,B,C=AB; 4..7 their negatives.
def q8_product(a,b):
    sign=(a//4+b//4)%2
    x,y=a%4,b%4
    if x==0:
        z=y
    elif y==0:
        z=x
    elif x==y:
        z=0
        sign^=1
    else:
        z=6-x-y
        if (x,y) not in ((1,2),(2,3),(3,1)):
            sign^=1
    return z+4*sign


def q8_table():
    return np.array([[q8_product(a,b) for b in range(8)] for a in range(8)],
                    dtype=np.uint8)


def representations():
    # Fixed analytic representations, not used to generate transition table.
    base=np.array([[[1,0],[0,1]],[[0,1j],[1j,0]],[[0,1],[-1,0]],
                   [[-1j,0],[0,1j]]],dtype=np.complex128)
    return np.concatenate((base,-base))


def discrete_q8(sequence):
    if type(sequence) is not int or sequence not in (0,1):
        raise ValueError("sequence")
    table=q8_table()
    n=1024
    state=np.zeros(n,dtype=np.uint8)
    for step in range(50):
        pa=step*8%n
        pb=(n-1-step*8)%n
        order=((pa,1),(pb,2)) if sequence==0 else ((pb,2),(pa,1))
        for pos,op in order:
            state[pos]=table[state[pos],op]
        state=table[state,np.roll(state,1)]
    return representations()[state],state.nbytes


def coaxial_vectorized(sequence):
    if type(sequence) is not int or sequence not in (0,1):
        raise ValueError("sequence")
    n=1024
    state=np.tile(np.eye(2,dtype=np.complex128),(n,1,1))
    matrices=representations()
    ops=(1,2) if sequence==0 else (2,1)
    for step in range(1,21):
        if step in (2,10):
            state[n//2]=state[n//2]@matrices[ops[0 if step==2 else 1]]
        old=state
        state=old@(np.roll(old,1,axis=0)+0.5*np.roll(old,-1,axis=0))
        r0=state[:,0,:]
        r1=state[:,1,:]
        norm0=np.linalg.norm(r0,axis=1)[:,None]
        r0=np.divide(r0,norm0,out=r0.copy(),where=norm0>0)
        r1=r1-np.sum(r1*r0.conj(),axis=1)[:,None]*r0
        norm1=np.linalg.norm(r1,axis=1)[:,None]
        r1=np.divide(r1,norm1,out=r1.copy(),where=norm1>0)
        state=np.stack((r0,r1),axis=1)
    return state


def complex_euler(omega,chirality):
    """Same finite recurrence via complex Hamiltonian arithmetic."""
    if omega not in (0.0,2.5,15.0) or type(chirality) is not int or chirality not in (-1,1):
        raise ValueError("field parameter")
    n=2048
    dx,dt=0.2,0.002
    x=np.arange(n)*dx
    u=np.exp(-(x-n*dx/2)**2/4).astype(np.complex128)
    d=np.exp(2j*np.pi*x/(n*dx))
    coupling=1j*np.sin(2*np.pi*x/(n*dx))*omega
    def lap(z):
        return (np.roll(z,-1)+np.roll(z,1)-2*z)/dx**2
    for step in range(60):
        u[(n//2+chirality*step*4)%n]+=0.5*dt
        hu=-0.5*lap(u)+0.1*np.abs(u)**2*u+coupling*d
        hd=-0.5*lap(d)+0.1*np.abs(d)**2*d+coupling*u
        u=u-1j*dt*hu
        d=d-1j*dt*hd
        mass=np.sum(np.abs(u)**2+np.abs(d)**2)
        if mass>0:
            scale=np.sqrt(100/mass)
            u*=scale
            d*=scale
    return u,d


def ring_observations(z):
    if not isinstance(z,np.ndarray) or z.ndim!=1 or not 32<=len(z)<=2048:
        raise ValueError("ring shape")
    if not np.all(np.isfinite(z)):
        raise ValueError("nonfinite ring")
    amplitude=np.abs(z)
    # Use product phases, not the upstream subtraction-and-wrap algorithm.
    delta=np.angle(np.roll(z,-1)*np.conj(z))
    return dict(winding=float(np.sum(delta)/(2*math.pi)),
                min_amplitude=float(np.min(amplitude)),max_phase_step=float(np.max(np.abs(delta))))


def admit_ring(z):
    observed=ring_observations(z)
    if observed["min_amplitude"]<=1e-8:
        raise ValueError("undefined or too-small contour magnitude")
    if observed["max_phase_step"]>=math.pi/2:
        raise ValueError("sampled phase step too large")
    return observed


def contour_samples(psi,center,radius,direction,n_points):
    if not isinstance(psi,np.ndarray) or psi.ndim!=2 or not all(16<=n<=128 for n in psi.shape):
        raise ValueError("field shape")
    if not np.all(np.isfinite(psi)):
        raise ValueError("nonfinite field")
    if type(center) is not tuple or len(center)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in center):
        raise ValueError("center")
    if type(radius) not in (int,float) or not math.isfinite(radius) or radius<=0:
        raise ValueError("radius")
    if direction not in ("CW","CCW") or type(n_points) is not int or not 32<=n_points<=256:
        raise ValueError("orientation/sample count")
    cy_limit,cx_limit=psi.shape
    cx,cy=center
    if cx-radius<0 or cy-radius<0 or cx+radius>cx_limit-1 or cy+radius>cy_limit-1:
        raise ValueError("contour out of bounds")
    theta=np.arange(n_points)*(2*math.pi/n_points)
    if direction=="CW":
        theta=theta[::-1]
    x=cx+radius*np.cos(theta)
    y=cy+radius*np.sin(theta)
    i=np.floor(x).astype(int)
    j=np.floor(y).astype(int)
    i1=np.minimum(i+1,cx_limit-1)
    j1=np.minimum(j+1,cy_limit-1)
    dx=x-i
    dy=y-j
    # Interpolate along x first, independently of upstream expanded weights.
    low=psi[j,i]+dx*(psi[j,i1]-psi[j,i])
    high=psi[j1,i]+dx*(psi[j1,i1]-psi[j1,i])
    return low+dy*(high-low)


def guarded_conventional(psi,center,radius,direction,n_points):
    return admit_ring(contour_samples(psi,center,radius,direction,n_points))


def analytic_field(width,charge,seed,noise=True):
    cx=cy=(width-1)/2
    y,x=np.indices((width,width),dtype=float)
    rng=np.random.default_rng(seed)
    phase=charge*np.arctan2(y-cy,x-cx)+rng.uniform(-math.pi,math.pi)
    if noise:
        phase+=rng.uniform(-0.02,0.02,size=(width,width))
    return np.exp(1j*phase), (cx,cy), width/4


def field_chirality(u,d):
    raw=ring_observations(d)
    try:
        admit_ring(d)
        winding_prediction=1 if raw["winding"]>0.5 else -1 if raw["winding"]<-0.5 else 0
        admitted=True
    except ValueError:
        winding_prediction=0
        admitted=False
    mass=np.abs(u)**2
    mid=len(mass)//2
    imbalance=float(np.sum(mass[mid+1:])-np.sum(mass[:mid]))
    centroid=1 if imbalance>1e-12 else -1 if imbalance<-1e-12 else 0
    return dict(**raw,winding_admitted=admitted,winding_prediction=winding_prediction,
                imbalance=imbalance,centroid_prediction=centroid)
