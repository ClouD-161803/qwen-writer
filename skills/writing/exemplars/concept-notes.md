# Exemplars from Claudio's concept notes

These are three of the 33 concept notes Claudio imported into the vault on 2026-08-17. Each is quoted verbatim from vault commit `40aa98a`, frontmatter included, before agents extended the notes.

## time-invariant (autonomous) dynamical system

Source: `atlas/concepts/time-invariant (autonomous) dynamical system.md`.

```markdown
---
aliases:
  - autonomous
  - time-invariant
---
A [[dynamical system]] $\dot{\boldsymbol{x}}(t) = \boldsymbol{f}(\boldsymbol{x}(t), t)$ is said to be _time-invariant_ if the dynamics $\boldsymbol{f}(\boldsymbol{x}(t), \cdot)$ do not depend on the time variable $t$. Thus, the system can be reformulated as
$$
\begin{equation}
	\dot{\boldsymbol{x}}(t) = \boldsymbol{f}(\boldsymbol{x}(t)).
\end{equation}
$$
```

## identity matrix

Source: `atlas/concepts/identity matrix.md`.

```markdown
The $n\times n$ identity matrix $\boldsymbol{I}_n$ is such that, for any vector $\boldsymbol{v} \in \mathbb{R}^n$
$$
\begin{equation}
	\boldsymbol{I} \boldsymbol{v} = \boldsymbol{v}, \qquad \boldsymbol{v}^T\boldsymbol{I} = \boldsymbol{v}^T.
\end{equation}
$$
The $n\times n$ identity matrix thus takes the form
$$
\begin{equation}
    \boldsymbol{I}_n =
    \begin{pmatrix}
        1 & 0 & \cdots & 0 \\
        0 & 1 & \cdots & 0 \\
        \vdots & \vdots & \ddots & \vdots \\
        0 & 0 & \cdots & 1
    \end{pmatrix}.
\end{equation}
$$
```

## monodromy matrix

Source: `atlas/concepts/monodromy matrix.md`.

```markdown
The _monodromy matrix_ of a [[periodic orbit]] is equal to the underlying system's [[state transition matrix (STM)]] $\boldsymbol{\Phi}(t, t_0)$ evaluated over one full [[orbital period]] $T$, written as
$$
\begin{equation}
	\boldsymbol{M} \coloneqq \boldsymbol{\Phi}(t_0+T, t_0).
\end{equation}
$$
### Monodromy matrix for the [[circular restricted three-body problem (CR3BP)|CR3BP]]
In the [[circular restricted three-body problem (CR3BP)|CR3BP]], since the [[dynamical system|system]] is [[Hamiltonian system|Hamiltonian]] (and also [[conservative system|conservative]]), the [[state transition matrix (STM)]] is [[symplectic matrix|symplectic]] ([[proof hamiltonian implies symplectic stm|proof]]), and hence so is the monodromy matrix.
```
