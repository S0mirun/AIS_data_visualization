module problem
    use collision, only: collision_detecton_points, Cal_Pen_to_Berth
    use runge_kutta
    use esso_osaka, only: MMG_LowSpeed_model
    use esso_osaka_vector_input, only: MMG_LowSpeed_model_vector_input
    use delay, only: delay_rudder_angle, delay_n_prop

    implicit none
    ! Physical values
    double precision, parameter :: Pi  = 4.0d0 * datan(1.0d0);
    double precision, parameter :: RD   = 180.0d0 / Pi;
    double precision, parameter :: DR   = Pi / 180.0d0
    ! Parameter for random wind generation
    integer, parameter :: DivOme = 200;
    double precision, parameter :: TLL    = 0.5d0;
    double precision, parameter :: THH    = 7.0d0;
    double precision, parameter :: Kwind  = 0.003d0;
    double precision, parameter :: tsmin       =   0.0d0   ! Lower Bound for switch time
    double precision, parameter :: tsmax       =   1.0d0   ! Upper Bound for switch time
    ! oarameter of berth collision detection for realistic berth
    integer, parameter :: Num_land_max = 10
    integer, parameter :: land_point_max = 100
    ! 2018/05/25 (YA) Parameters from CMAES-Berthing-Module-rev9_0
    integer, parameter :: Idisp = 1  ! 1 for debug
    integer :: Ndiv;
    integer :: PointNum;
    integer :: step_max;
    integer :: obj_switch
    integer :: format_input, origin_switch, format_berth;
    integer :: Num_land, Num_point_in_land(Num_land_max)
    integer :: switch_wind;
    integer :: IRPS_Switching, IBowThruster, ISternThruster;
    integer :: switch_waypoint, num_waypoint
    double precision :: tmin, tmax, dtc, dts;
    DOUBLE PRECISION :: rudmax, propmax, bthrustermax, sthrustermax  
    double precision :: tf;
    double precision :: xf( 6 );
    double precision :: Xint( 6 ), Xint_offset( 6 ), Xint_offset_local( 6 );
    double precision :: Xfin( 6 ),Xfin_offset( 6 ), Xfin_offset_local( 6 ), xf_tol( 6 ) 
    double precision :: lon_origin, lat_origin
    double precision :: lon_land(Num_land_max, land_point_max), lat_land(Num_land_max, land_point_max)
    double precision :: x_land(Num_land_max, land_point_max), y_land(Num_land_max, land_point_max)
    double precision :: Thruster_speed_max;
    double precision :: Wind_Direction, AVG_Wind_Velocity, Domegawind, TranLwind, TranHwind, PeakOwind, XDwind;
    double precision :: w1, w2, wL, wU, wpsi, w_WP_pen, Obj
    double precision :: width_margin_max, width_margin_min, longi_margin_max_long, longi_margin_max_short, longi_margin_min
    double precision :: upper_lim_speed_margin, lower_lim_speed_margin;
    double precision :: waypoint_tol
    double precision , allocatable :: XX(:);
    double precision , allocatable :: XXmean(:);
    double precision , allocatable :: Randomwind(:), Omegawind(:), Spectrumwind(:), ampwind(:);
    integer :: jjj;
    integer :: iii
    character :: GOMI
    integer :: N ! dimension
    double precision :: min_loss
    double precision, allocatable :: min_rudder(:), min_propeller(:), min_bt(:), min_st(:)
    double precision, allocatable :: lon_waypoint(:), lat_waypoint(:), x_waypoint(:), y_waypoint(:)
    integer :: n_WP
    double precision, allocatable :: x_WP(:), y_WP(:), d_WP_tol(:)
    double precision, allocatable :: psi_WP(:), psi_WP_tol(:)
    double precision, allocatable :: U_WP(:), U_WP_tol(:)
    double precision, allocatable :: r_WP(:), r_WP_tol(:)
contains
    !------------------------------------------------------------------------
    !------------------------------------------------------------------------
    ! 2018/05/25 (YA) Problem Interface: Initialization
    subroutine initialize_problem( filename, filename2 )
        implicit none
        character(*), intent(in) :: filename, filename2;
        !----------------------------------------------------------------------
        double precision :: x_offset_to_midhiship, y_offset_to_midhiship;
        double precision :: diff_Lon(2), diff_lat(2), Dist, Co, Dist_m, course
        ! Initialize Module Variables
        ! TO_BE_MODIFIED
        character(*), parameter :: OUTPUTSETTING = 'OutputCmaesSetting.txt';
        integer, parameter :: FIDI = 21 ! Output file ID
        integer, parameter :: FIDOS = 22 ! Visualization file ID
        character(20) varname
        integer :: i, j, iw1, iw2, Ndenominator;
        open( 10, file = filename, action='read', status='old')
        read( 10, * ) varname, N
        close( 10 )
        ! Condition of manuevering simulation
        open( FIDI, file = filename2, action='read', status='old');
        ! Output the calculation condition delivering for figure plot in MATLAB
        open( FIDOS, file  =OUTPUTSETTING, status='replace' )
        !
        !   Input the time discretization from the file
        !   dtc must be a multiple of dts
        read(FIDI,*)GOMI;read(FIDI,*)GOMI;read(FIDI,*)GOMI;
        read(FIDI, *)tmin
        read(FIDI, *)tmax
        read(FIDI,'(I11,6X,A17)')IRPS_Switching;
        read(FIDI,'(I11,6X,A17)')IBowThruster;
        read(FIDI,'(I11,6X,A17)')ISternThruster;
        read(FIDI, *)rudmax
        read(FIDI, *)propmax
        read(FIDI, *)bthrustermax
        read(FIDI, *)sthrustermax
        read(FIDI,*)GOMI;
        read(FIDI,'(F11.7,6X,A17)')dtc;
        read(FIDI,'(F11.7,6X,A17)')dts;
        !   Input weights in the objective function
        read(FIDI,*)GOMI;
        read(FIDI,'(I11,6X,A17)')obj_switch;
        !read(FIDI,'(I11,6X,A17)')iw1;
        read(FIDI,*)w1;
        read(FIDI,*)w2;
        read(FIDI,*)wL
        read(FIDI,*)wU
        read(FIDI,*)wpsi
        read(FIDI,*)w_WP_pen
        !   Input the parameters for collision detection points
        read(FIDI,*)longi_margin_max_long
        read(FIDI,*)longi_margin_max_short
        read(FIDI,*)longi_margin_min
        read(FIDI,*)width_margin_max    
        read(FIDI,*)width_margin_min
        read(FIDI,*)upper_lim_speed_margin
        read(FIDI,*)lower_lim_speed_margin
        !   Input the initial and final conditions from the file
        read(FIDI,*)GOMI;
        read(FIDI,'(I11,6X,A17)')format_input;
        read(FIDI,'(I11,6X,A17)')origin_switch;
        read(FIDI,'(F11.7,6X,A17)')x_offset_to_midhiship;
        read(FIDI,'(F11.7,6X,A17)')y_offset_to_midhiship;
        if(format_input==1)then
            ! input format: X-Y coordinate in m  (local coordinate)
            do i = 1, 6
                read( FIDI,'(F12.7,6X,A17)' )Xint_offset_local( i );
            end do;
            do i = 1, 6
                read( FIDI,'(F12.7,6X,A17)' )Xfin_offset_local( i );
            end do;
            ! convert to midship
            Xint(:) = Xint_offset_local(:)
            Xint(1) = Xint_offset_local(1) - (x_offset_to_midhiship * cos(Xint(5)) + y_offset_to_midhiship * sin(Xint(5)))
            Xint(3) = Xint_offset_local(3) - (x_offset_to_midhiship * sin(Xint(5)) + y_offset_to_midhiship * cos(Xint(5)))

            Xfin(:) = Xfin_offset_local(:)
            Xfin(1) = Xfin_offset_local(1) - (x_offset_to_midhiship * cos(Xfin(5)) + y_offset_to_midhiship * sin(Xfin(5)))
            Xfin(3) = Xfin_offset_local(3) - (x_offset_to_midhiship * sin(Xfin(5)) + y_offset_to_midhiship * cos(Xfin(5)))
        elseif(format_input==2)then
            ! input format: Latitude and Longitude
                    ! input format: X-Y coordinate in m
            do i = 1, 6
                read( FIDI,* )Xint_offset( i );
            end do;
            do i = 1, 6
                read( FIDI,* )Xfin_offset( i );
            end do;

            !!! lat and lon to local coordinate
            ! define origin to convert to X-Y coordinate
            if(origin_switch==1)then
                ! set end point as origin (for berthing)
                lon_origin = Xfin_offset(1)
                lat_origin = Xfin_offset(3)
                Xint_offset_local(:) = Xint_offset(:)
                Xfin_offset_local(:) = Xfin_offset(:)

                ! convert to local coord.
                Xfin_offset_local(1) = 0.0d0
                Xfin_offset_local(3) = 0.0d0
                diff_Lon = (/lon_origin, Xint_offset(1)/)
                diff_Lat = (/lat_origin, Xint_offset(3)/)
                call CalDistCo(diff_Lon, diff_Lat, Dist, Co)
                dist_m= Dist*1852d0;
                course  = co * DR;
                Xint_offset_local(1) = dist_m * cos(course)
                Xint_offset_local(3) = dist_m * sin(course)            

                ! convert to midship
                Xint(:) = Xint_offset_local(:)
                Xint(1) = Xint_offset_local(1) - (x_offset_to_midhiship * cos(Xint(5)) + y_offset_to_midhiship * sin(Xint(5)))
                Xint(3) = Xint_offset_local(3) - (x_offset_to_midhiship * sin(Xint(5)) + y_offset_to_midhiship * cos(Xint(5)))

                Xfin(:) = Xfin_offset_local(:)
                Xfin(1) = Xfin_offset_local(1) - (x_offset_to_midhiship * cos(Xfin(5)) + y_offset_to_midhiship * sin(Xfin(5)))
                Xfin(3) = Xfin_offset_local(3) - (x_offset_to_midhiship * sin(Xfin(5)) + y_offset_to_midhiship * cos(Xfin(5)))

            elseif(origin_switch==2)then
                ! set start point as origin (for unberthing)
                lon_origin = Xint_offset(1)
                lat_origin = Xint_offset(3)
                Xint_offset_local(:) = Xint_offset(:)
                Xfin_offset_local(:) = Xfin_offset(:)
                ! convert to local coord.
                xint_offset_local(1) = 0.0d0
                xint_offset_local(3) = 0.0d0
                diff_Lon= (/lon_origin, Xfin_offset(1)/)
                diff_Lat = (/lat_origin, Xfin_offset(3)/)
                call CalDistCo(diff_Lon ,Diff_lat, Dist, Co)
                dist_m= Dist*1852d0;
                course  = co * DR;
                Xfin_offset_local(1) = dist_m * cos(course)
                Xfin_offset_local(3) = dist_m * sin(course)

                ! convert to midship
                Xint(:) = Xint_offset_local(:)
                Xint(1) = Xint_offset_local(1) - (x_offset_to_midhiship * cos(Xint(5)) + y_offset_to_midhiship * sin(Xint(5)))
                Xint(3) = Xint_offset_local(3) - (x_offset_to_midhiship * sin(Xint(5)) + y_offset_to_midhiship * cos(Xint(5)))

                Xfin(:) = Xfin_offset_local(:)
                Xfin(1) = Xfin_offset_local(1) -(x_offset_to_midhiship * cos(Xfin(5)) + y_offset_to_midhiship * sin(Xfin(5)))
                Xfin(3) = Xfin_offset_local(3) -(x_offset_to_midhiship * sin(Xfin(5)) + y_offset_to_midhiship * cos(Xfin(5)))

            endif
        endif

        ! input berth information
        read(FIDI,*)GOMI;

        read(FIDI,'(I11,6X,A17)')format_berth;  !0: simple stragth line, 1: realistic berth, 2: realistic berth with X-Y coord.
        if(format_berth==1)then
            ! read input file
            read(FIDI,'(I11,6X,A17)')Num_land;
            do i=1,Num_land
                read(FIDI, *)Num_point_in_land(i)
                do j = 1,Num_point_in_land(i)
                    read(FIDI, *)lon_land(i,j), lat_land(i,j)
                enddo
            enddo
            ! convert to local coord
            do i=1,Num_land
                do j=1,Num_point_in_land(i)
                diff_Lon = (/lon_origin, lon_land(i,j)/)
                diff_Lat = (/lat_origin, lat_land(i,j)/)
                call CalDistCo(diff_Lon, diff_Lat, Dist, Co)
                dist_m= Dist*1852d0;
                course  = co * DR;
                x_land(i,j) = dist_m * cos(course)
                y_land(i,j) = dist_m * sin(course)
                end do
            end do
        elseif(format_berth==2)then
            ! read input file
            read(FIDI,'(I11,6X,A17)')Num_land;
            do i=1,Num_land
                read(FIDI, *)Num_point_in_land(i)
                do j = 1,Num_point_in_land(i)
                    read(FIDI, *)x_land(i,j), y_land(i,j)
                enddo
            enddo
        end if

        !   Input the tolerance of final states from the file
        read(FIDI,*)GOMI;
        do i = 1, 6
            read( FIDI,'(F11.7,6X,A17)' )xf_tol( i );
        end do;
        !   Input wind condition from the file
        read(FIDI,*)GOMI;
        read(FIDI,'(I11,6X,A17)')switch_wind;  !0: off, 1: regular wind, 2: irregular wind
        read(FIDI,'(F11.7,6X,A17)')Wind_Direction;
        read(FIDI,'(F11.7,6X,A17)')AVG_Wind_Velocity;
        
        ! input waypoint setting
        read(FIDI,*)GOMI;
        read(FIDI,*)n_WP;
        allocate( x_WP( n_WP ), y_WP( n_WP ), d_WP_tol( n_WP ) )
        allocate( psi_WP( n_WP ), psi_WP_tol( n_WP ) )
        allocate( U_WP( n_WP ), U_WP_tol( n_WP ) )
        allocate( r_WP( n_WP ), r_WP_tol( n_WP ) )
        do i = 1, n_WP
            read(FIDI,*)x_WP( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)y_WP( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)d_WP_tol( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)psi_WP( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)psi_WP_tol( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)U_WP( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)U_WP_tol( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)r_WP( i );
        end do
        do i = 1, n_WP
            read(FIDI,*)r_WP_tol( i );
        end do
        close( FIDI );
        !   Definition of the number neccesary for numerical simulation
        Ndiv     = int(dtc/dts);
        Ndenominator = 2;    ! one for tf and one for ts
        if(IBowThruster == 1)   Ndenominator = Ndenominator + 1;
        if(ISternThruster == 1) Ndenominator = Ndenominator + 1;

        PointNum = (N - 2) / Ndenominator; ! 
        step_max = PointNum * Ndiv;
        min_loss = 1e10;
        !   Output these calculation setting for figure plot in MATLAB
        write(FIDOS,'(I11,6X,A17)')  N,          '! N              ';
        write(FIDOS,'(I11,6X,A17)')  Ndiv,       '! Ndiv           ';
        write(FIDOS,*)tmin,       '! tmin           ';
        write(FIDOS,*)tmax,       '! tmax           ';
        write(FIDOS,'(F11.7,6X,A17)')tsmin,      '! tsmin          ';
        write(FIDOS,'(F11.7,6X,A17)')tsmax,      '! tsmax          ';
        write(FIDOS,'(F11.7,6X,A17)')rudmax,     '! rudmax         ';
        write(FIDOS,'(F11.7,6X,A17)')propmax,    '! propmax        ';
        write(FIDOS,'(F11.7,6X,A17)')bthrustermax,'! bthrustermax    ';
        write(FIDOS,'(F11.7,6X,A17)')sthrustermax,'! sthrustermax    ';
        write(FIDOS,'(I11,6X,A17)')  DivOme,     '! DivOme         ';
        write(FIDOS,'(F11.7,6X,A17)')TLL,        '! TLL            ';
        write(FIDOS,'(F11.7,6X,A17)')THH,        '! THH            ';
        write(FIDOS,'(F11.7,6X,A17)')Kwind,      '! Kwind          ';
        !
        allocate(XX(N), XXmean(N))
        allocate(min_rudder(PointNum), min_propeller(PointNum),min_bt(PointNum),min_st(PointNum))
        !----------------------------------------------------------------------
    end subroutine initialize_problem

    ! 2018/05/25 (YA) Problem Interface: Evaluation Main
    subroutine fobj1d(x, f)
        implicit none
        double precision, intent(in) :: x(:)
        double precision, intent(out) :: f
        double precision :: Totalcollision_value
    !----------------------------------------------------------------------
    ! Compute the objective function value for x and store it into f
    ! TO_BE_MODIFIED
        call BerthingSimulation(f, Totalcollision_value, N, x, &
        &                      step_max, PointNum);
      ! print *, f, Totalcollision_value
      ! print *, x(1)
      ! print *, '----------------------------------------------------------------'
        !----------------------------------------------------------------------
        if(f < min_loss) then
            min_loss = f
            min_rudder = x(2:PointNum+1)
            min_propeller  =x(PointNum+2:2*PointNum+1)
            if(IBowThruster==1)then
                min_bt = x(2*PointNum+2:3*PointNum+1)
            else
                min_bt = 0.0d0
            endif
            if(ISternThruster==1)then
                min_st = x(3*PointNum+2:4*PointNum+1)
            else
                min_st = 0.0d0
            endif            
        end if
    end subroutine fobj1d

    ! 2018/05/25 (YA) Problem Interface: Evaluation Called in CMA-ES
    subroutine fobj2d(itr, x, f)
        implicit none
        double precision, intent(in) :: x(:, :)
        double precision, intent(out) :: f(:)
        !----------------------------------------------------------------------
        ! Compute the objective function value for each x(:, i) and store the
        ! objective value in f(i).
        integer :: i, n
        !   Coefficients relating to random number
        integer :: itr, seed, NTAB, idum, iy;
        integer, allocatable, dimension(:) :: iv;
        !
        n = size(f)
        !
        ! Generation of random number
        ! Do not change the following values in outside of sub. RandomGen_modified_by_Maki.
        NTAB = 32; idum = 123456789; iv = 0; iy = 0;
        allocate( iv(NTAB) );
        allocate( Randomwind(DivOme) );
        allocate( Omegawind(DivOme) );
        allocate( Spectrumwind(DivOme) );
        allocate( ampwind(DivOme) );
        !
        if(switch_wind == 2)then;
            seed = - itr; ! Seed number
            do i = 1, DivOme;
                call RandomGen_Modified_by_Maki(seed, Randomwind(i), NTAB, iv, iy, idum);    !  Generate the random num.
                Randomwind(i) = Randomwind(i) * 2.0d0 * Pi; ! Conversion: [0, 1]-->[0, 2 * pi]
            end do;
            !
            ! Generation of indivisual wave
            PeakOwind = Pi * AVG_Wind_Velocity / (200.0d0 * sqrt(15.0d0));
            TranLwind = TLL * PeakOwind;
            TranHwind = THH * PeakOwind;
            Domegawind = (TranHwind - TranLwind) / dble(DivOme);
            do i = 1, DivOme;
                Omegawind(i) = TranLwind + Domegawind * dble(2 * i - 1) * 0.5d0;         ! Wind frequency
                XDwind = 600.0d0 * Omegawind(i) / (Pi * AVG_Wind_Velocity); 
                Spectrumwind(i) = 4.0d0 * Kwind * AVG_Wind_Velocity ** 2 / Omegawind(i) * XDwind ** 2 / (1.0d0 + XDwind ** 2) &
                                    & ** (4.0d0 / 3.0d0); ! Wind spectrum 
                ampwind(i) = sqrt(2.0d0 * Spectrumwind(i) * Domegawind)
            end do;
        end if;
        !
        !$omp parallel
        !$omp do
        do i = 1, n
            call fobj1d(x(:, i), f(i));
        end do
        !$omp end do
        !$omp end parallel
        !
        deallocate( Randomwind );
        deallocate( Omegawind );
        deallocate( Spectrumwind );
        deallocate( ampwind );
    !----------------------------------------------------------------------
    end subroutine fobj2d
    !------------------------------------------------------------------------
    
    subroutine save_action()
        open(70, file='Action.txt', status='replace')
        write(70,'(I0)') PointNum
        write(70,100) min_rudder      
        write(70,100) min_propeller
        write(70,100) min_bt
        write(70,100) min_st
        close(70)
        100 format(30(f13.10,1X))
    end subroutine save_action

    subroutine BerthingSimulation(Obj, Totalcollision_value, dim, XX, step_max, PointNum);
        implicit none
        integer, intent(in) :: dim, step_max, PointNum;
        double precision, intent(in) :: XX(dim);
        double precision, intent(out) :: Obj, Totalcollision_value;
        ! variables
        integer :: i, j, k, kk
        integer :: Ndiv, nt, ni;
        integer, parameter :: point_of_collision = 13
        double precision :: xsave(step_max+1,6), X(6);
        double precision :: delta_rudder(PointNum), n_prop(PointNum), n_bow(PointNum), n_stern(PointNum);
        double precision :: tf, dtf, Obj_final_cond;
        double precision :: time(step_max+1), dxdt(6);
        double precision :: scale, lpp, breadth, draft, LL, alfa, Y_wall, XPos, YPos , psi, U_ship, r;
        double precision :: xp(point_of_collision), yp(point_of_collision)
        DOUBLE PRECISION :: DiffY(point_of_collision),collision_value(point_of_collision)
        double precision :: argument_angle(point_of_collision), semi_major_axis, semi_minor_axis
        DOUBLE PRECISION :: x_psizero(point_of_collision), y_psizero(point_of_collision)
        double precision :: penetration_value(point_of_collision,Num_land_max)
        double precision :: Xdeviation(6), TotalDeviation;
        double precision :: tfsRatio, ts, ti;
        double precision :: xf_corrected(6),xf_weighted(6), xf_tol_weighted(6);
        double precision :: Obj_waypoint, dist_waypoint(num_waypoint), dist_waypointall(step_max+1)

        double precision :: k1(6), k2(6), k3(6), k4(6)
        double precision :: pp(24), pp_scaled(24), mmg_params(69)
        character(*), parameter :: pp_csv         = 'inputfile\principal_particulars_EssoOsaka3m.csv'
        character(*), parameter :: mmg_params_csv = 'inputfile\MMG_params_EssoOsaka3m.csv'
        character(32) :: GOMI
        
        double precision :: XX2(dim)

        logical :: logical_penetration(point_of_collision,Num_land_max)

        double precision :: d_from_WP( n_WP ), delta_psi( n_WP ), P_WP_pos( n_WP ), P_WP_psi( n_WP ), P_WP_U( n_WP ), P_WP_r( n_WP ), P_WP_temp( n_WP ), P_WP( n_WP )
        
        double precision :: n_prop_current, delta_rudder_current
        !
        !! input parameters from files
        ! pp
        open(20, file = pp_csv, action='read', status='old')
        read(20,'()') 
        do i = 1, 24
            read(20,*) GOMI, pp(i)
        enddo
        close(20)
        ! mmg params
        open(21, file = mmg_params_csv, action='read', status='old')
        read(21,'()') 
        do i = 1, 69
            read(21,*) GOMI, mmg_params(i)
        enddo
        close(21)
        !  Principal Particulars
        !!!!! this code use model test result to substitute real scale values.
        !! scale setting
        scale = 103.80d0/3.0d0 ! =34.6
        pp_scaled(:)  = pp(:)
        pp_scaled(1)  = pp(1)  * scale ! lpp
        pp_scaled(2)  = pp(2)  * scale ! breadth
        pp_scaled(3)  = pp(3)  * scale ! draft
        pp_scaled(6)  = pp(6)  * scale ! dia_prop
        pp_scaled(8)  = pp(8)  * scale**2.0d0 ! area_rudder
        pp_scaled(10) = pp(10) * scale ! x_pos_rudder  
        pp_scaled(11) = pp(11) * scale ! D_bthrust
        pp_scaled(12) = pp(12) * scale ! D_sthrust
        pp_scaled(13) = pp(13) * scale ! x_bowthrust_loc
        pp_scaled(14) = pp(14) * scale ! x_stnthrust_loc
        pp_scaled(16) = pp(16) * scale**2.0d0 ! area_projected_trans
        pp_scaled(17) = pp(17) * scale**2.0d0 ! area_projected_lateral
        pp_scaled(18) = pp(18) * scale**2.0d0 ! AOD
        pp_scaled(19) = pp(19) * scale ! LCW
        pp_scaled(20) = pp(20) * scale ! LCBR
        pp_scaled(21) = pp(21) * scale ! HBR
        pp_scaled(22) = pp(22) * scale ! HC
        lpp     = pp_scaled(1)
        breadth = pp_scaled(2)
        draft   = pp_scaled(3)
        
        !!! debug !!!
        if (Idisp == 1) then
            ! open(99, file = 'XXopt.csv', status = 'old', action = 'read')
            ! read(99, '()')
            open(99, file = 'Control_input_for_debug.txt', status = 'old', action = 'read')
            do i = 1, dim
               read(99,*) XX2(i)
            enddo
            close(99)
        else
            XX2(:) = XX(:)
        endif
        
        !   Dimentionalization of final time and control input
        tf = tmin + (tmax - tmin) * (XX2(1) + 1.0d0) * 0.5d0;   
    
        delta_rudder(1:PointNum) = rudmax  * XX2(2: PointNum + 1);
        n_prop  (1:PointNum) = propmax * XX2(PointNum + 2: 2 * PointNum + 1);
        if(IBowThruster == 1)then; 
            n_bow (1:PointNum) = bthrustermax * XX2(2 * PointNum + 2: 3 * PointNum + 1);
        else
             n_bow (1:PointNum) = 0.0d0;
        end if;
        if(ISternThruster == 1)then; 
            n_stern (1:PointNum) = sthrustermax * XX2(3 * PointNum + 2: 4 * PointNum + 1);
        else
             n_stern (1:PointNum) = 0.0d0;
             
        end if;
    
        !   restrict prop. rev.  swithiching
        ts = tsmin + (tsmax - tsmin) * (XX(dim) + 1.0d0) * 0.5d0;
        tfsRatio=ts;
        if(tfsRatio>1.0d0)tfsRatio=1.01d0;
        if(IRPS_Switching == 1) then
            do i=1,PointNum
                ti=dble(i)/dble(PointNum);
                if(ti<tfsRatio)then;
                    n_prop(i)= abs(n_prop(i));
                else;
                    n_prop(i)=-abs(n_prop(i));
                end if;
            end do;
        endif
        !
        Ndiv= int( dtc / dts );
        nt  = int( tf / dts );
        dtf = tf - dble( nt ) * dts;
        !                             <= insert here
        time(1)=0.0d0;
        !----------
        xsave(:, :) = 0.0d0; 
        xsave(1, :) = Xint(:);
        ! Initialization
        collision_value = 0.0d0;
        Totaldeviation = 0.0d0; 
        P_WP = 10 ** 10

        n_prop_current = 0.0d0
        delta_rudder_current = 0.0d0

        !
        do i = 1, step_max;
            X = xsave(i, :);
            ni=int((i-1)/Ndiv)+1;
            ! considering reaction delay of actuators
            call delay_n_prop(n_prop(ni), n_prop_current, dts)
            call delay_rudder_angle(delta_rudder(ni), delta_rudder_current, dts)
            if(i<=nt)then

            ! Runge-Kutta method
                call MMG_LowSpeed_model_vector_input(k1, X,                    delta_rudder_current, n_prop_current, n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params, 1)
                call MMG_LowSpeed_model_vector_input(k2, X + 0.5d0 * k1 * dts, delta_rudder_current, n_prop_current, n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params, 1)
                call MMG_LowSpeed_model_vector_input(k3, X + 0.5d0 * k2 * dts, delta_rudder_current, n_prop_current, n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params, 1)
                call MMG_LowSpeed_model_vector_input(k4, X + 1.0d0 * k3 * dts, delta_rudder_current, n_prop_current, n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params, 1)
                dxdt = (1.0d0 * k1 + 2.0d0 * k2 + 2.0d0 * k3 + 1.0d0 * k4) / 6.0d0
                time(i + 1) = dble(i - 1) * dts + dtf;
                xsave(i + 1, :) = xsave(i, :) + dxdt * dtf;
            else if(i==nt+1)then
                call MMG_LowSpeed_model_vector_input(dxdt, X,                  delta_rudder_current, n_prop_current, n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity, pp_scaled, mmg_params, 1)
                time(i + 1) = dble(i - 1) * dts + dtf;
                xsave(i + 1, :) = xsave(i, :) + dxdt * dtf;
            else ! when exit the loop, i will be add +1
                exit
            endif

            Xpos = xsave(i+1,1) !----------> (2018/06/07, AM) Bug Fixed
            Ypos = xsave(i+1,3)
            U_ship = sqrt( xsave( i+1, 2 ) ** 2.0d0 + xsave( i+1, 4 ) ** 2.0d0 )
            psi = xsave(i+1,5)
            r = xsave(i+1,6)
                
                ! if(i<=nt)then
            !     !    Runge-Kutta method 
            !     call rk4_mmg(dxdt,dts,MMG_LowSpeed_model, X, &
            !     &            delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity);
    
            !     !    Update time and state variables
            !     time(i+1) = dble(i) * dts;
            !     xsave(i+1,:) = xsave(i, :) + dxdt * dts;
            ! else if(i==nt+1)then
            !     ! Euler method    
            !     call MMG_LowSpeed_model(dxdt, X, &
            !     &                       delta_rudder(ni), n_prop(ni), n_bow(ni), n_stern(ni), Wind_Direction, AVG_Wind_Velocity);
            !     !    Update time and state variables
            !     time(i + 1) = dble(i - 1) * dts + dtf;
            !     xsave(i + 1, :) = xsave(i, :) + dxdt * dtf;
            ! else  ! when exit the loop, i will be add +1
            !     exit
            ! end if
            !!!! collision detection for teardrop ellipse
                call collision_detecton_points(xp, yp, lpp, breadth,& 
                & xsave(i+1,1), xsave(i+1,2), xsave(i+1,3), xsave(i+1,4), xsave(i+1,5),&
                & point_of_collision, &
                & longi_margin_max_long, longi_margin_max_short, longi_margin_min, &
                & width_margin_max,  width_margin_min, &
                & upper_lim_speed_margin, lower_lim_speed_margin)
            !
            !    Calculate the error between final point and enstateneous point. 
            do j = 1, 6;
                if(j==1.or.j==3)then
                    Xdeviation(j) = (Xfin(j) - xsave(i + 1,j))/wl;
                elseif(j==2.or.j==4)then
                    Xdeviation(j) = (Xfin(j) - xsave(i + 1,j))/wU;
                elseif(j==5)then
                   Xdeviation(j) =abs(atan2(sin(Xfin(j)-xsave(i + 1,j)), cos(Xfin(j) - xsave(i + 1,j))))  *wpsi
                elseif(j==6)then
                    Xdeviation(j) = (Xfin(j) - xsave(i + 1,j))*wl/wU;
                    endif
            end do;
            !
            !    Calculate the exceedance value from boundary
            if(i <= nt)then !
              TotalDeviation = TotalDeviation + dot_product(Xdeviation, Xdeviation) * dts;
            else if (i == nt + 1)then
              TotalDeviation = TotalDeviation + dot_product(Xdeviation, Xdeviation) * dtf;
            end if;
            !! collision computation
            if(format_berth==0)then
                !
                !    Calculate the exceedance value from boundary
                DiffY = Y_wall - yp
                if(i<=nt)then 
                    collision_value = collision_value(:) - min(DiffY(:), 0.0d0) * dts
                else if(i==nt+1)then
                    collision_value = collision_value(:) - min(DiffY(:), 0.0d0) * dtf
                end if;
            elseif(format_berth==1 .or. format_berth==2)then        
                ! calculate collision betweeen ship and realistic berth
                do k=1,point_of_collision
                    call Cal_Pen_to_Berth( logical_penetration(k,:), penetration_value(k,:), &
                    & Num_land, Num_point_in_land, x_land, y_land, xp(k), yp(k), Num_land_max, land_point_max)
                end do
                !
                if(i<=nt)then 
                    collision_value(1:point_of_collision) = collision_value(1:point_of_collision) &
                    &                                        + sum(penetration_value,dim=2)* dts
                else if(i==nt+1)then
                    collision_value(1:point_of_collision) = collision_value(1:point_of_collision) & 
                    &                                        + sum(penetration_value,dim=2)* dtf
                end if;
            endif
            ! calculate penalty on way point
            do j = 1, n_WP
                ! position
                d_from_WP( j ) = sqrt( ( Xpos - x_WP( j ) ) ** 2.0d0 + ( Ypos - y_WP( j ) ) ** 2.0d0 )
                if ( d_from_WP( j ) <= d_WP_tol( j ) )then
                    P_WP_pos( j ) = ( d_from_WP( j ) / d_WP_tol( j ) ) ** 2.0d0
                else
                    P_WP_pos( j ) = w_WP_pen * ( d_from_WP( j ) / d_WP_tol( j ) ) ** 2.0d0
                end if
                ! heading
                delta_psi( j ) = abs( atan2( sin( psi - psi_WP( j ) ), cos( psi - psi_WP( j ) ) ) )
                if ( delta_psi( j ) <= psi_WP_tol( j ) )then
                    P_WP_psi( j ) = ( delta_psi( j ) / psi_WP_tol( j ) ) ** 2.0d0
                else
                    P_WP_psi( j ) = w_WP_pen * ( delta_psi( j ) / psi_WP_tol( j ) ) ** 2.0d0
                end if
                ! speed
                if ( abs( U_ship - U_WP( j ) ) <= U_WP_tol( j ) )then
                    P_WP_U( j ) = ( ( U_ship - U_WP( j ) ) / U_WP_tol( j ) ) ** 2.0d0
                else
                    P_WP_U( j ) = w_WP_pen * ( ( U_ship - U_WP( j ) ) / U_WP_tol( j ) ) ** 2.0d0
                end if
                ! yawing angle velosity
                if ( abs( r - r_WP( j ) ) <= r_WP_tol( j ) )then
                    P_WP_r( j ) = ( ( r - r_WP( j ) ) / r_WP_tol( j ) ) ** 2.0d0
                else
                    P_WP_r( j ) = w_WP_pen * ( ( r - r_WP( j ) ) / r_WP_tol( j ) ) ** 2.0d0
                end if
                ! calculate way point penalty
                P_WP_temp( j ) = P_WP_pos( j ) + P_WP_psi( j ) + P_WP_U( j ) + P_WP_r( j )
                if ( P_WP_temp( j ) < P_WP( j ) )then
                    P_WP( j ) = P_WP_temp( j )
                end if
            end do
        end do

        Totalcollision_value = sum(abs(collision_value(1:point_of_collision)))
        
        if ( i < step_max ) then
            xf(:) = xsave(i, :)
        else
            xf(:) = xsave(step_max + 1, :)
        end if
        !
        xf_corrected = xf(:);
        !
        do j = 1, 6;
            if(j==2 .and. origin_switch==2)then  ! for unberthing condition on u_velo, lat lon input
                if(  xf( j ) >= Xfin( j ) ) xf_corrected( j ) = Xfin( j );
            elseif(j==2 .and. origin_switch==3)then  ! for unberthing condition on u_velo, X-Y coordinate input
                if(  xf( j ) >= Xfin( j ) ) xf_corrected( j ) = Xfin( j );    
            elseif(j==5)then
                if(abs(atan2(sin(xf( j ) - Xfin( j )), cos(xf( j ) - Xfin( j )))) <=xf_tol(j))then
                    xf_corrected( j ) = Xfin( j );
                endif
            else
                if( abs( xf( j ) - Xfin( j ) ) <= abs( xf_tol( j ) )) xf_corrected( j ) = Xfin( j );
            endif 
            
        end do;
        !
        !   Calculation of objective function
        !   Basically this is minimum time problem
        Obj = 0.0d0  ! Objective function value
        Obj_waypoint = 0.0d0 ! Objective function waypoint portion
        !
        if( obj_switch == 1 )then;
            !   Objective function 1
            do j = 1, 6;
                if(j==1.or.j==3)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wl;
                elseif(j==2.or.j==4)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wU;
                elseif(j==5)then
                   xf_weighted(j) =abs(atan2(sin(Xfin(j)-xf_corrected(j)), cos(Xfin(j) - xf_corrected(j)))) *wpsi
                elseif(j==6)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))*wl/wU;
                endif
            end do;
            Obj_final_cond = dot_product(xf_weighted,xf_weighted) * TotalDeviation; 
            !
            Obj = Obj + w1 * Obj_final_cond;
            !   Add penalty 2 (For avoiding collision risk against berth)
            Obj = Obj + w2 * Totalcollision_value;
            
        else if( obj_switch == 2 )then;
            !   Objective function 2 (This idea was provided by Prof. Akimoto on 4/1/2020)
            do j = 1, 6;
                if(j==1.or.j==3)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wl;
                    xf_tol_weighted(j) = xf_tol(j)/wl;
                elseif(j==2.or.j==4)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wU;
                    xf_tol_weighted(j) = xf_tol(j)/wU;
                elseif(j==5)then
                    xf_weighted(j) =abs(atan2(sin(Xfin(j)-xf_corrected(j)), cos(Xfin(j) - xf_corrected(j)))) *wpsi
                    xf_tol_weighted(j) = xf_tol(j)*wpsi; 
                elseif(j==6)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))*wl/wU;
                    xf_tol_weighted(j) = xf_tol(j)*wl/wU;
                endif
            end do;
            Obj_final_cond = max( w1*dot_product(xf_weighted,xf_weighted), dot_product( xf_tol_weighted, xf_tol_weighted ) ) * TotalDeviation; 
            !
            Obj = Obj + Obj_final_cond;
            !   Add penalty 2 (For avoiding collision risk against berth)
            Obj = Obj + w2 * Totalcollision_value;
        else if( obj_switch == 3 )then;
            !   Objective function 3 (obj func which not use xdiviation during maneuver, only end stage)
            do j = 1, 6;
                if(j==1.or.j==3)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wl;
                    xf_tol_weighted(j) = xf_tol(j)/wl;
                elseif(j==2.or.j==4)then
                        xf_weighted(j) = (xf_corrected(j) - Xfin(j))/wU;
                        xf_tol_weighted(j) = xf_tol(j)/wU; 
                elseif(j==5)then
                   xf_weighted(j) =abs(atan2(sin(Xfin(j)-xf_corrected(j)), cos(Xfin(j) - xf_corrected(j)))) *wpsi
                    xf_tol_weighted(j) = xf_tol(j)*wpsi; 
                elseif(j==6)then
                    xf_weighted(j) = (xf_corrected(j) - Xfin(j))*wl/wU;
                    xf_tol_weighted(j) = xf_tol(j)*wl/wU;
                endif
            end do;
            
            Obj_final_cond = max( w1 * dot_product(xf_weighted,xf_weighted), dot_product( xf_tol_weighted, xf_tol_weighted ) ) * tf; 
            !
            Obj = Obj +  Obj_final_cond;
            !   Add penalty 2 (For avoiding collision risk against berth)
            Obj = Obj + w2 * Totalcollision_value;
            ! add wat point penalty
            Obj = Obj + sum( P_WP )
        end if;
        if(Obj==0.0d0)then
            print *, 'TotalDeviation ', TotalDeviation
            print *, 'xf_corrected ', xf_corrected
            print *, 'xsave= ', xsave
            print *, 'xfin= ', xfin
            print *, 'dts= ', dts
            print *, 'dtf= ', dtf
            print *, 'tf= ', tf
            print *, 'nt= ', nt
            print *, 'xf_tol= ', xf_tol
            print *, 'Delta = ', delta_rudder
            print *, 'n_prop=', n_prop
            print *,  'n_bow=', n_bow
            print *,  'n_stern=', n_stern
            print *, 'XX= ', XX
         !   print *, 'Totalcollision_value ', Totalcollision_value
        end if
        
        !
        ! DEBUG CODE
        if(Idisp==1)then
            open(34,FILE='Trajecotry.csv'   ,STATUS='replace',action = 'write')
            time=0.0d0
            do i=1,nt+1
                ni=int((i-2)/Ndiv)+1;
                write(34,'(F15.7,10(2X,F15.7))')&
                time(i),xsave(i,1),xsave(i,2),xsave(i,3),xsave(i,4),xsave(i,5),xsave(i,6),delta_rudder(ni), n_prop(ni),n_bow(ni),n_stern(ni);
                time(i + 1) = time(i) + dts
            end do
            write(*,*)'trajectory output completed';
            stop
        end if
        !
    end subroutine BerthingSimulation

    !------------------------------------------------------------------
    !
    ! This version is modified to modern description by AM (4/29/2019). 
    !
    ! Long period (> 2E18) random number generator of L'Ecuyer with
    ! Bays-Durham shuffle and added safegaurds.  Returns a uniform
    ! random deviate between 0.0 and 1.0 (exclusive of the end values).
    ! Call with idum a negative integer to initialize; thereafter, do
    ! not alter idum between successive deviates in a sequence.  RNMX
    ! should approximate the largest floating value that is less than 1.
    !
    !   ****************** idum is negative integer ******************
    !
    !  (C) Copr. 1986-92 Numerical Recipes
    !
    subroutine RandomGen_Modified_by_Maki(idum, random, NTAB, iv, iy, idum2)
        integer :: j, k;
        integer :: idum, IM1, IM2, IMM1, IA1, IA2, IQ1, IQ2, IR1, IR2, NDIV;
        integer, intent(inout) :: NTAB, iv(NTAB), iy, idum2;
        double precision :: Random;
        double precision :: ran2, AM, EPS, RNMX;
        PARAMETER (IM1 = 2147483563, IM2 = 2147483399,&
        &     AM = 1.0d0 / IM1, IMM1 = IM1 - 1, &
        &     IA1 = 40014, IA2 = 40692, IQ1 = 53668, IQ2 = 52774,&
        &     IR1 = 12211, IR2 = 3791,&
        &     EPS = 1.2e-7, RNMX = 1.0d0 - EPS)
        !
        NDIV = 1 + int (IMM1 / NTAB);
        !
        if (idum <= 0) then
            idum = max(-idum, 1)
            idum2 = idum
            do j = NTAB + 8, 1, -1
                k = int(idum / IQ1);
                idum = IA1 * (idum - k * IQ1) - k * IR1
                if (idum < 0)then;
                    idum = idum + IM1;
                end if;
                if (j <= NTAB)then;
                    iv(j) = idum;
                end if;
            enddo
            iy = iv(1);
        endif
        k = int (idum / IQ1);
        idum = IA1 * (idum - k * IQ1) - k * IR1;
        if (idum < 0)then;
            idum = idum + IM1;
        end if;
        k = int(idum2 / IQ2);
        idum2 = IA2 * (idum2 - k * IQ2) - k * IR2;
        if (idum2 < 0)then;
            idum2 = idum2 + IM2;
        end if;
        j = 1 + int(iy / NDIV);
        iy = iv(j) - idum2;
        iv(j) = idum;
        if(iy < 1)then;
            iy=iy+IMM1
        end if;
        ran2 = min(AM * iy, RNMX);
        random = dble(ran2);
        !
    end subroutine RandomGen_Modified_by_Maki;

    subroutine CalDistCo(ALong,ALat,Dist,Co)
    !****************************************************************************    
    !  compute disntance traveled and course of ship by of 2 latitude and longitude of points using 漸長緯度航法
    !  input are DICIMAL DEGREE (ddd.dddd)
    !
    !   Input variables
    !   ALong: Longitude vector of two points [start end](deg.)
    !   ALat:  Latitude vector of two point [start end](deg.)
    !
    !   Output variables
    !   dist: distance traveled（min, to convert to meter, *1852）
    !   co: course (degree, north = 0)
    !
    !****************************************************************************
        implicit none
        double precision :: ALong(2),ALat(2),Dist,CO
        double precision :: AM1,AM2,AMD,ALongD,ALatD,ALatM,ADep
        !
        ! Calculating the Earth as a sphere
        !  compute 
        AM1=7915.7045D0*log10(tan((45.0D0+ALat(1)/2.0D0)*DR))
        AM2=7915.7045D0*log10(tan((45.0D0+ALat(2)/2.0D0)*DR))
        !  compute meri-dional parts (unit: min)
        AMD=AM2-AM1
        !  compute latidude diff (unit: degree)
        ALatD=ALat(2)-ALat(1)
        !  compute longitude diff (unit:min)
        ALongD=(ALong(2)-ALong(1))*60.0D0
        ! compute middle latitude
        ALatM=(ALat(2)+ALat(1))/2.0D0
        ! compute touzaikyo(departure)
        ADep=ALongD*cos(ALatM*DR)
        ! compute course by mean middle latitude sailing
        if (abs(ADep) <= epsilon(1.0d0) .and. abs(ALatD) <= epsilon(1.0d0))then
            co = 0.0d0;
        else
            co = atan2(ADep/60.0D0, ALatD);
        endif
        if (co > 2*pi)then
            co = co-2.0d0*pi;
        elseif (co < 0.0d0)then
            co = co + 2.0d0*pi;
        endif
        
        Co=Co*RD
        
        !!! COMPUTE traveled distance
        ! around 90 deg and 270 deg, use middle latitude sailing    
        if ( co >= 89.0D0 .and. co <= 91.0D0)then
            dist = sqrt( ( ALatD * 60.0D0 ) * ( ALatD * 60.0D0 ) + ( ADep ) * ( ADep ) );
        elseif (co >= 269.0D0 .and. co <= 271.0D0)then
            dist = sqrt( ( ALatD * 60.0D0 ) * ( ALatD * 60.0D0 ) + ( ADep ) * ( ADep ) );
        else
            !  use mercator's method to compute course
            if (abs(ALongD) <= epsilon(1.0d0) .and. abs(AMD) <= epsilon(1.0d0))then
                co =0.0d0;
            else
                co =  atan2( ALongD , AMD  );
            endif
            
            if (co > 2.0d0*pi)then
                co = co-2.0d0*pi;
            elseif (co < 0.0d0)then
                co = co + 2.0d0*pi;
            endif
            co = co * RD;
            ! compute traveled distance
            dist = abs( ( ALatD ) * 60.0D0 / cos( co * DR ) );
        endif 
    end subroutine CalDistCo
end module problem
